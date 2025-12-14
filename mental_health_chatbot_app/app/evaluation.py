# services/evaluation_service.py
from sentence_transformers import SentenceTransformer, util
from textblob import TextBlob
from app import db
from sqlalchemy.orm import Session

from app.utils import _score

# Load embedding model once globally
model = SentenceTransformer('all-MiniLM-L6-v2')


def compute_suggestion_alignment(suggestion_text: str, generated_text: str) -> float:
    """
    Compare KB suggestion (what we intended the model to expand) vs the generated text.
    Returns cosine similarity in [0,1] (clamped).
    """
    try:
        embeddings = model.encode([suggestion_text, generated_text], convert_to_tensor=True)
        sim = util.cos_sim(embeddings[0], embeddings[1]).item()
        return round(max(0.0, sim), 3)
    except Exception:
        return 0.0


def compute_emotion_uplift(user_text: str, generated_text: str) -> float:
    """
    Measures sentiment shift: reward responses that uplift negative user sentiment.
    Returns score in [0,1].
    """
    try:
        user_sentiment = TextBlob(user_text).sentiment.polarity
        gen_sentiment = TextBlob(generated_text).sentiment.polarity
        uplift = gen_sentiment - user_sentiment

        # Simple normalized mapping -> [0,1]
        # If user negative and response more positive -> higher score
        # If user positive and response similar -> higher score
        if user_sentiment < 0:
            # normalized improvement (if gen_sentiment = +1 and user = -1 => 1)
            score = (uplift) / (1 - user_sentiment)  # can exceed 1; clamp below
        else:
            # User is neutral or positive -> reward both positivity and closeness
            alignment = 1 - abs(uplift)
            avg_positivity = (gen_sentiment + user_sentiment) / 2
            # Combine them (weighted)
            score = 0.6 * alignment + 0.4 * avg_positivity

        score = max(0.0, min(1.0, score))
        return round(score, 3)
    except Exception:
        return 0.0
    
def compute_empathy_helpfulness_score(generated_text: str) -> float:
    """
    Measures how empathetic/helpful the model's response sounds.
    Higher if it semantically resembles empathetic, supportive phrases.
    """
    try:
        empathy_refs = [
            "I understand how you feel",
            "It’s okay to feel this way",
            "You’re not alone",
            "It might help to",
            "Remember that",
            "You can try",
            "Take a deep breath",
            "It's natural to feel this way",
            "You’re doing your best",
            "Be kind to yourself"
        ]
        ref_embeddings = model.encode(empathy_refs, convert_to_tensor=True)
        resp_embedding = model.encode(generated_text, convert_to_tensor=True)

        cosine_scores = util.cos_sim(resp_embedding, ref_embeddings)
        score = float(cosine_scores.max())  # best similarity
        return round(score, 3)
    except Exception:
        return 0.0


def log_evaluation_db(user_text: str, generated_text: str, suggestion_text: str = None,
                      user_id=None, session_id=None, db_session: Session = None):
    """
    Compute metrics and save into DB.
    NOTE: suggestion_text must be the original KB suggestion (or concatenated top-k KB text)
    """
    if db_session is None:
        return

    # Fallback if suggestion_text not provided: use user_text (safer than None)
    suggestion_text = suggestion_text or user_text

    suggestion_score = compute_suggestion_alignment(suggestion_text, generated_text)
    uplift_score = compute_emotion_uplift(user_text, generated_text)
    empathy_helpfulness_score = compute_empathy_helpfulness_score(generated_text)

    log_entry = db.EvaluationLog(
        user_id=user_id,
        session_id=session_id,
        user_text=user_text,
        generated_text=generated_text,
        suggestion_alignment=str((_score(suggestion_score))),
        emotion_uplift_score=str(uplift_score),
        empathy_helpfulness_score=str(_score(empathy_helpfulness_score))
    )
    db_session.add(log_entry)
    db_session.commit()

