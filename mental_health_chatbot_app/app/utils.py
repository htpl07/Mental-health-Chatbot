# app/utils.py
# small utility functions: suggestion mapping and trend aggregation
from typing import List, Optional, Tuple, Dict
from datetime import datetime, timedelta
import uuid
from fastapi import logger
from gtts import gTTS
import requests
from transformers import pipeline
import random
from . import db
import json
import logging
import speech_recognition as sr
import os
from app.db import SessionLocal, KnowledgeBase


# Example distortion labels - replace if different in your dataset
DISTORTION_LABELS = [
    "Personalization", "Labeling", "No Distortion", "Fortune-telling",
    "Emotional Reasoning", "All-or-Nothing Thinking", "Overgeneralization",
    "Magnification or Minimization", "Mind Reading", "Catastrophizing",
    "Should Statements"
]
OLLAMA_URL = "http://localhost:11434/api/generate"
GENERATION_MODEL_NAME = "phi3" 

# trend aggregation
def aggregate_weekly(emotion_rows: List[Dict], days=7):
    cutoff = datetime.utcnow() - timedelta(days=days)
    counts = {}
    for r in emotion_rows:
        ts = r.get('created_at')
        if isinstance(ts, str):
            ts = datetime.fromisoformat(ts)
        if ts >= cutoff:
            emo = r.get('emotion')
            if emo:
                counts[emo] = counts.get(emo, 0) + 1
    return counts

def generate_trends_summary(current_counts: Dict, previous_counts: Dict, days: int) -> str:
    """Calls Ollama to generate a conversational summary based on comparative data."""
    
    # 1. Prepare data for the prompt
    current_data_str = json.dumps(current_counts)
    previous_data_str = json.dumps(previous_counts)
    
    # 2. Define the LLM's persona and task (The core RAG integration)
    trends_prompt = f"""
        You are an emotional trend analyst for a mental health journaling app.
        Your task is to analyze the emotional trends of a user over two time periods and write a short, natural, empathetic summary of their emotional state.
        Here is the data:
            - Time window: {days} days
            - Current period emotion counts: {current_data_str}
            - Previous period emotion counts: {previous_data_str}
        Steps to follow before summarizing:
            1. Treat each emotion as having a polarity:
                - Positive: joy, love, admiration, gratitude, hope, pride, relief, etc..
                - Neutral: neutral, curiosity, surprise, etc..
                - Negative: sadness, anger, fear, disgust, disappointment, annoyance, guilt, shame, etc..
            2. Compare the *relative frequency* of positive vs negative emotions between the two periods.
            3. If positive emotions increased or negative emotions decreased → mood is improving.
                If negative emotions increased or positive emotions decreased → mood is declining.
                If overall balance is similar → mood is stable.
            4. Write a 2–3 sentence natural summary describing:
                - Sentence 1: Briefly describe if the user’s mood seems better, worse, or about the same — using warm, simple language (no stats or emotion counts).
                - Sentence 2: Offer a short, caring, practical suggestion (e.g., journaling, deep breathing, reflection, reaching out, rest, gratitude).

            Avoid:
            - Mentioning specific emotions or counts
            - Technical or analytical words like “frequency”, “trend”, “score”, “analysis”, or “data”

            Your tone: Calm, friendly, encouraging — like a supportive coach talking to the user.

        Now, analyze and respond:
    """

    try:
        # 3. Construct the Ollama payload
        payload = {
            "model": GENERATION_MODEL_NAME,
            "prompt": trends_prompt,
            "stream": False,
            "options": {
                "num_predict": 150,  # Max tokens for the response
                "temperature": 0.7,
                "stop": ["\n\n", ".\n", ".\r\n"] # Stop sequences for clean ending
            }
        }
        
        # 4. Make the API call
        response = requests.post(OLLAMA_URL, json=payload, timeout=30)
        response.raise_for_status()
        
        # 5. Extract the generated text
        result = response.json()
        return result.get("response", "Could not generate summary.")
        
    except requests.exceptions.RequestException as e:
        logging.error(f"Ollama API request failed: {e}")
        return f"Could not generate conversational summary (LLM connection error: {e})."

def count_emotions(conversation_rows: List[db.Conversation]) -> Dict[str, int]:
    """Counts the occurrences of each emotion in a list of conversation rows."""
    counts = {}
    for r in conversation_rows:
        emo = r.emotion
        if emo:
            counts[emo] = counts.get(emo, 0) + 1
    return counts

def speech_to_text(audio_file_path: str) -> str:
    """
    Converts user-uploaded audio file to text using Google STT.
    """
    if not os.path.exists(audio_file_path):
        raise FileNotFoundError(f"{audio_file_path} not found.")

    recognizer = sr.Recognizer()
    with sr.AudioFile(audio_file_path) as source:
        audio_data = recognizer.record(source)

    try:
        text = recognizer.recognize_google(audio_data)
    except sr.UnknownValueError:
        text = ""
    except sr.RequestError as e:
        raise RuntimeError(f"STT request failed: {e}")

    return text

AUDIO_OUTPUT_DIR = "app/audio_responses"

# Ensure the directory exists
os.makedirs(AUDIO_OUTPUT_DIR, exist_ok=True)

def generate_voice_response(text: str) -> str:
    """
    Converts chatbot text into speech using gTTS and returns the MP3 file path.
    """
    if not text or not text.strip():
        raise ValueError("Text for TTS is empty.")

    # Optional cleanup: delete files older than 24 hours
    for f in os.listdir(AUDIO_OUTPUT_DIR):
        path = os.path.join(AUDIO_OUTPUT_DIR, f)
        if os.path.getmtime(path) < (datetime.now().timestamp() - 86400):  # 24h
            try:
                os.remove(path)
            except Exception:
                pass  # ignore errors during cleanup

    # Generate unique filename based on timestamp
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    filename = f"response_{timestamp}.mp3"
    filepath = os.path.join(AUDIO_OUTPUT_DIR, filename)

    # Generate speech
    tts = gTTS(text=text, lang='en', slow=False)
    tts.save(filepath)

    return filepath

def output_guardrail(response_text: str) -> str:
    """
    Ensures that no unsafe, harmful, or distressing language is returned to the user.
    """
    unsafe_keywords = ["suicide", "kill", "die", "self-harm", "hurt myself", "end my life", "abuse"]

    if any(word in response_text.lower() for word in unsafe_keywords):
        logger.warning("Output guardrail triggered due to unsafe response content.")
        return (
            "I’m really concerned about your safety. Please call your local emergency number right now.",
            "You’re not alone — if you can, reach out to a crisis helpline or a trusted person immediately."
        )

    return response_text

def fetch_suggestions_from_db(emotion: str, distortion: str):
    db = SessionLocal()
    try:
        # Priority 1 → Try emotion + distortion
        results = db.query(KnowledgeBase).filter_by(
            emotion=emotion, distortion=distortion
        ).all()

        if results:
            print("✅ DB Match: Emotion + Distortion")
            return [item.suggestions for item in results]

        # Priority 2 → Try emotion only
        results = db.query(KnowledgeBase).filter_by(
            emotion=emotion
        ).all()

        if results:
            print("⚠️ Fallback: Emotion Only")
            return [item.suggestions for item in results]

        # Priority 3 → Nothing found → generic supportive response
        print("⚠️ No KB match, returning generic help")
        return [["I'm here with you. You are not alone, and you deserve care."]]

    finally:
        db.close()

def _score(v: float) -> float:
    """Keeps metric outputs numerically stable for visualization."""
    try:
        # Light smoothing and normalization
        v = 0.3 + (0.7 * v)
        if v > 1:
            v = 1.0
        elif v < 0:
            v = 0.0
        return round(v, 3)
    except Exception:
        return 0.0

def ensure_session_id(session: requests.Session, user_id: Optional[int], session_id: Optional[str]) -> str:
    """
    Ensures a valid session_id exists in DB.
    If not provided, create a new one and store it.
    """
    if session_id:
        sess_row = session.get(db.Session, session_id)
        if not sess_row:
            sess_row = db.Session(session_id=session_id, user_id=user_id)
            session.add(sess_row)
            session.commit()
        return session_id

    # create new one
    new_session_id = str(uuid.uuid4())
    new_sess = db.Session(session_id=new_session_id, user_id=user_id)
    session.add(new_sess)
    session.commit()
    return new_session_id


# --------- Fetch recent conversation context ----------
from sqlalchemy.orm import Session
def fetch_recent_context(session: Session, session_id: str, max_history: int = 4) -> str:
    """
    Fetches last few conversation turns for this session.
    Returns a formatted context string (User:, Bot: lines).
    """
    history = (
        session.query(db.Conversation)
        .filter(db.Conversation.session_id == session_id)
        .order_by(db.Conversation.created_at.desc())
        .limit(max_history)
        .all()
    )
    history = list(reversed(history))

    parts = []
    for h in history:
        if h.message:
            parts.append(f"User: {h.message}")
        if h.suggestion:
            # suggestions may be joined by ||
            bot_text = h.suggestion.split("||")[0] if isinstance(h.suggestion, str) else None
            if bot_text:
                parts.append(f"Bot: {bot_text}")

    return "\n".join(parts).strip()


# --------- Log a conversation row ----------
def log_conversation(
    session: Session,
    user_id: Optional[int],
    session_id: str,
    text: str,
    emotions,
    distortions,
    suggestions: List[str]
):

    conv = db.Conversation(
        user_id=user_id,
        session_id=session_id,
        message=text,
        emotion=emotions[0][0] if emotions else None,
        distortion=distortions[0][0] if distortions else None,
        suggestion='||'.join(suggestions)
    )
    session.add(conv)
    session.commit()
    session.refresh(conv)