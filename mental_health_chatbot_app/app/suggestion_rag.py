# app/suggestion_rag.py (VectorDB + Ollama Integrated)
import random
from typing import List, Optional
import requests
import logging

from app.vector_search import search_coping_embeddings
from app.utils import output_guardrail

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# --- Config ---
GENERATION_MODEL_NAME = "phi3"  # Ollama model name
OLLAMA_API_URL = "http://localhost:11434/api/generate"

# Crisis keywords
CRISIS_KEYWORDS = [
    "suicide", "end my life", "kill myself", "i want to die",
    "i'm going to kill myself", "hurt myself", "cant go on",
    "cannot go on", "want to die", "die by suicide"
]


class RAGSuggester:
    def __init__(self):
        # No local embeddings or KB JSON file now — all retrieval happens via pgvector
        logger.info("RAGSuggester initialized. Using pgvector + bge-small-en-v1.5 for retrieval.")
        logger.info("LLM model: %s at %s", GENERATION_MODEL_NAME, OLLAMA_API_URL)

    # Crisis detection
    def _is_crisis(self, user_text: str) -> bool:
        ut = user_text.lower() if user_text else ""
        return any(k in ut for k in CRISIS_KEYWORDS)

    # Vector retrieval from Postgres
    def retrieve(self, user_text: str, emotion: str, distortion: str, top_k: int = 8):
        # Step 1: Use pgvector retrieval
        candidates = search_coping_embeddings(user_text, top_k=top_k * 3)

        # Step 2: Metadata filter (optional)
        filtered = []
        for c in candidates:
            emo_ok = (not emotion) or (c["emotion"] and emotion.lower() in c["emotion"].lower())
            dist_ok = (not distortion) or (c["distortion"] and distortion.lower() in c["distortion"].lower())
            if emo_ok and dist_ok:
                filtered.append((1.0 - c["score"], c))  # invert distance for score
        if not filtered:
            filtered = [(1.0 - c["score"], c) for c in candidates]

        filtered.sort(key=lambda x: x[0], reverse=True)
        logger.info("Top vector candidates: %s", [round(s, 3) for s, _ in filtered[:top_k]])

        # Return same format expected by _generate_response()
        return [
            (
                s,
                {
                    "text": item["text"],
                    "prompt_template": item.get("prompt_template", ""),
                    "emotion": item.get("emotion", "none"),
                    "distortion": item.get("distortion", "none"),
                    "topic": item.get("topic", "none"),
                },
            )
            for s, item in filtered[:top_k]
        ]

    # Generate empathetic response using Ollama
    def _generate_response(self, user_text: str, context: dict, full_input:Optional[str] = None) -> str:
        history_part = ""
        if full_input and len(full_input.strip()) > 0:
            history_part = f"Here is the recent conversation context for reference:\n{full_input}\n\n"
        prompt = (
            f"You are a highly compassionate, focused mental health assistant. "
            f"Your goal is to provide a single, supportive, and **actionable** response. "
            f"**RULE 1:** Start with empathy (1 sentence). "
            f"**RULE 2:** Immediately follow with a clear, specific, immediate action the user can take. "
            f"**RULE 3:** End with encouragement (1 sentence). "
            f"Keep the tone warm, concise, and focused on relief.\n\n"
            f"{history_part}"
            f"User's Input: '{user_text}'\n"
            f"**CORE SUGGESTION:** '{context['text']}'\n"
            f"Guidance on Tone/Focus: '{context['prompt_template']}'\n\n"
            f"Your response:\n###"
        )
        try:
            payload = {
                "model": GENERATION_MODEL_NAME,
                "prompt": prompt,
                "stream": False,
                "options": {
                    "num_predict": 120,
                    "temperature": 0.7,
                    # "stop": ["\n\n", ".\n", ".\"", ".\n\n", "\n"],
                    "stop": ["###"],
                },
            }

            response = requests.post(OLLAMA_API_URL, json=payload, timeout=30)
            response.raise_for_status()

            result = response.json()
            generated_text = result.get("response", "").strip()

            # Clean up output
            if generated_text.startswith(prompt):
                generated_text = generated_text[len(prompt):].strip()

            safe_text = output_guardrail(generated_text)
            return (
                safe_text
                if safe_text
                else context.get(
                    "text",
                    "I hear you. Try talking with a trusted person about how you're feeling.",
                )
            )

        except requests.exceptions.RequestException as e:
            logger.error(f"Ollama API request failed (Is Ollama running?): {e}")
            return context.get(
                "text",
                "I'm sorry, I'm having trouble connecting right now. Please consider talking to someone you trust.",
            )
        except Exception as e:
            logger.error(f"LLM generation failed: {e}")
            return context.get(
                "text",
                "I'm sorry, I'm having trouble providing a suggestion right now. Please consider talking to someone you trust.",
            )

    # Public interface: get suggestions
    def get_suggestions(
        self, user_text: str, emotion: Optional[str], distortion: Optional[str], return_k: int = 1, full_input:Optional[str] = None,
    ) -> List[str]:
        # Crisis check
        if user_text and self._is_crisis(user_text):
            return [
                "⚠️ I’m really concerned about your safety. Please call your local emergency number right now.",
                "You’re not alone — if you can, reach out to a crisis helpline or a trusted person immediately.",
            ]

        # Retrieve top suggestions from pgvector
        top_candidates = self.retrieve(user_text, emotion, distortion)

        if not top_candidates:
            return [
                "I hear you. It might help to talk with someone you trust about how you’re feeling."
            ]

        # Pick one candidate (you can change to random.choice if you prefer variety)
        chosen_candidate = top_candidates[0]
        core_suggestion_text = chosen_candidate[1].get("text", "")
        response = self._generate_response(user_text, chosen_candidate[1], full_input=full_input)
        return [response, core_suggestion_text]


_suggester = None


def get_rag_suggester():
    global _suggester
    if _suggester is None:
        _suggester = RAGSuggester()
    return _suggester


def rag_get_suggestions(
    user_text: str, emotions: List[List], distortions: List[List], full_input:Optional[str] = None,
) -> List[str]:
    emo_label = emotions[0][0] if (emotions and len(emotions) > 0) else None
    dist_label = distortions[0][0] if (distortions and len(distortions) > 0) else None
    suggester = get_rag_suggester()
    return suggester.get_suggestions(
        user_text=user_text, emotion=emo_label, distortion=dist_label, full_input=full_input
    )

