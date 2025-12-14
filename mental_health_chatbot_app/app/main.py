# app/main.py
# FastAPI app wiring everything together

from datetime import datetime, timedelta, timezone
import os
from fastapi import FastAPI, File, HTTPException, Depends, UploadFile, Form
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse
from requests import session
from sqlalchemy.orm import Session
from fastapi import BackgroundTasks
from app.evaluation import log_evaluation_db
from . import db
from .models import init_models, predict_emotions, predict_distortions
from .schemas import PredictRequest, PredictResponse, SignupRequest, LoginRequest, HistoryItem
from .utils import aggregate_weekly, DISTORTION_LABELS, ensure_session_id, fetch_recent_context, generate_trends_summary, count_emotions, generate_voice_response, log_conversation , speech_to_text
from passlib.context import CryptContext
from app.suggestion_rag import rag_get_suggestions
from sqlalchemy import func

pwd_context = CryptContext(
    schemes=["argon2", "pbkdf2_sha256"],  # stronger than bcrypt
    deprecated="auto"
)

app = FastAPI(title="Mental Health Chatbot Backend")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:3000"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"], 
)

# Allow CORS for frontend during development
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Initialize DB session dependency
def get_db():
    db_session = db.SessionLocal()
    try:
        yield db_session
    finally:
        db_session.close()

# Startup: load models once
@app.on_event("startup")
def startup_event():
    print('Loading models...')
    tokenizer, emo_model, distortion_pipe = init_models()
    # Ensure DB tables exist
    db.Base.metadata.create_all(bind=db.engine)
    print('Startup complete: models + DB ready')

# -------- Auth endpoints (very basic) ----------
@app.post('/signup')
def signup(req: SignupRequest, session: Session = Depends(get_db)):
    # simple username/email uniqueness checks
    existing = session.query(db.User).filter((db.User.username==req.username)|(db.User.email==req.email)).first()
    if existing:
        raise HTTPException(400, 'username or email already exists')
    hashed = pwd_context.hash(req.password)
    user = db.User(username=req.username, email=req.email, password_hash=hashed)
    session.add(user)
    session.commit()
    session.refresh(user)
    return {'user_id': user.user_id, 'username': user.username}

@app.post('/login')
def login(req: LoginRequest, session: Session = Depends(get_db)):
    user = session.query(db.User).filter(db.User.username==req.username).first()
    if not user or not pwd_context.verify(req.password, user.password_hash):
        raise HTTPException(401, 'Invalid credentials')
    # For simplicity return user id (in prod use JWT)
    return {'user_id': user.user_id, 'username': user.username}


@app.post('/predict', response_model=PredictResponse)
def predict(req: PredictRequest, background_tasks: BackgroundTasks, session: Session = Depends(get_db)):
    text = req.text.strip()
    if not text:
        raise HTTPException(400, 'Empty text')

    # Always ensure a session_id (for user or guest)
    session_id = ensure_session_id(session, req.user_id, req.session_id)

    # Get small conversation context
    context_str = fetch_recent_context(session, session_id)
    full_input = (context_str + "\n" if context_str else "") + f"User: {text}"

    # Emotion/distortion detection
    emotions = predict_emotions(full_input, top_k=3, threshold=0.25)
    distortions = predict_distortions(full_input, candidate_labels=DISTORTION_LABELS, multi_label=False, threshold=0.3)

    # RAG suggestion
    suggestions = rag_get_suggestions(user_text=text,emotions=emotions,distortions=distortions,full_input=full_input)
    generated_text = suggestions[0] if suggestions else ""

    # Log conversation
    log_conversation(session, req.user_id, session_id, text, emotions, distortions, suggestions)

    # Background evaluation
    background_tasks.add_task(log_evaluation_db, text, generated_text, req.user_id, session_id, session)

    # Return response
    return {
        'text': text,
        'emotions': emotions,
        'distortions': distortions,
        'suggestion': suggestions,
        'session_id': session_id
    }

@app.get('/history')
def history(user_id: int, limit: int = 100, session: Session = Depends(get_db)):
    rows = session.query(db.Conversation).filter(db.Conversation.user_id==user_id).order_by(db.Conversation.created_at.desc()).limit(limit).all()
    out = []
    for r in rows:
        out.append({
            'convo_id': r.convo_id,
            'text': r.message,
            'emotions': r.emotion,
            'distortion': r.distortion,
            'suggestion': r.suggestion,
            'created_at': r.created_at.isoformat()
        })
    return out

@app.get('/trends_overall')
def trends_overall(user_id: int, days: int = 7, session: Session = Depends(get_db)):
    rows = session.query(db.Conversation).filter(db.Conversation.user_id==user_id, db.Conversation.created_at>= (datetime.now(timezone.utc) - timedelta(days=days))).all()
    # simpler approach: run raw query for counts
    # fallback: return last n rows if no aggregation
    flat = [{'created_at': r.created_at.isoformat(), 'emotion': r.emotion} for r in rows]
    agg = aggregate_weekly(flat, days)
    return {'window_days': days, 'emotion_counts': agg}

@app.get('/trends')
def trends(user_id: int, days: int = 7, session: Session = Depends(get_db)):
    
    # 1. RETRIEVE ALL CONVERSATIONS, sorted by date (descending)
    rows_all = session.query(db.Conversation).filter(
        db.Conversation.user_id == user_id
    ).order_by(db.Conversation.created_at.desc()).all()

    if not rows_all:
        return {
            'window_days': days,
            'current_period_counts': {},
            'previous_period_counts': {},
            'summary': "No conversation data available for this user."
        }

    # 2. SLICE THE DATA into Current (P1) and Previous (P2) periods
    required_count = days * 2
    
    # P1 (Current): The N most recent entries
    rows_p1 = rows_all[:days]
    
    # P2 (Previous): The N entries immediately preceding P1
    rows_p2 = rows_all[days:required_count]
    
    if not rows_p1:
        return {
            'window_days': days,
            'current_period_counts': {},
            'previous_period_counts': count_emotions(rows_p2),
            'summary': "No recent data available to form the current period."
        }
    current_counts = count_emotions(rows_p1)
    previous_counts = count_emotions(rows_p2)
    
    summary_text = generate_trends_summary(current_counts, previous_counts, days)
    return {
        'window_days': days,
        'current_period_counts': current_counts,
        'previous_period_counts': previous_counts,
        'summary': summary_text
    }

# @app.get('/trends') # based on date
# def trends(user_id: int, days: int = 7, session: Session = Depends(get_db)):
#     # 1. FIND LATEST ACTIVE DATE (Critical change for gap handling)
#     max_date_row = session.query(func.max(db.Conversation.created_at)).filter(
#         db.Conversation.user_id == user_id
#     ).one_or_none()
    
#     if not max_date_row or not max_date_row[0]:
#         return {
#             'window_days': days,
#             'current_period_counts': {},
#             'previous_period_counts': {},
#             'summary': "No conversation data available for this user."
#         }
        
#     max_date = max_date_row[0].replace(tzinfo=timezone.utc)
#     period_start_p1 = max_date - timedelta(days=days)
#     period_start_p2 = max_date - timedelta(days=days * 2)

#     # 3. Query for P1 (Current Period: [max_date - days] to [max_date])
#     rows_p1 = session.query(db.Conversation).filter(
#         db.Conversation.user_id == user_id,
#         db.Conversation.created_at >= period_start_p1,
#         db.Conversation.created_at <= max_date
#     ).all()
    
#     # 4. Query for P2 (Previous Period: [max_date - 2*days] to [max_date - days])
#     rows_p2 = session.query(db.Conversation).filter(
#         db.Conversation.user_id == user_id,
#         db.Conversation.created_at >= period_start_p2,
#         db.Conversation.created_at < period_start_p1
#     ).all()

#     # 5. Aggregate Counts
#     current_counts = count_emotions(rows_p1)
#     previous_counts = count_emotions(rows_p2)
    
#     # 6. Generate Conversational Summary using LLM (Ollama)
#     summary_text = generate_trends_summary(current_counts, previous_counts, days)

#     # 7. Return Data Structure
#     return {
#         'window_days': days,
#         'current_period_counts': current_counts,
#         'previous_period_counts': previous_counts,
#         'summary': summary_text
#     }

AUDIO_UPLOAD_DIR = "app/audio_uploads"
os.makedirs(AUDIO_UPLOAD_DIR, exist_ok=True)

@app.post("/speech_predict")
def speech_predict(background_tasks: BackgroundTasks,file: UploadFile = File(...), user_id: int = Form(None), session_id: str = Form(None), session: Session = Depends(get_db)):
    """
    Speech-to-speech chatbot:
    - Converts uploaded audio to text
    - Predicts emotions, distortions, suggestions
    - Logs conversation in DB
    - Returns text + audio + metadata
    """
    # 1️⃣ Save uploaded audio
    upload_path = os.path.join(AUDIO_UPLOAD_DIR, file.filename)
    with open(upload_path, "wb") as f:
        f.write(file.file.read())

    # 2️⃣ Convert speech to text
    try:
        text = speech_to_text(upload_path).strip()
    except Exception as e:
        raise HTTPException(status_code=400, detail=f"STT failed: {e}")

    if not text:
        raise HTTPException(status_code=400, detail="Could not understand the audio.")

    # 3️⃣ Predict emotions, distortions, suggestions
    emotions = predict_emotions(text, top_k=3, threshold=0.25)
    distortions = predict_distortions(text, candidate_labels=DISTORTION_LABELS, multi_label=False, threshold=0.3)
    suggestions = rag_get_suggestions(text, emotions, distortions)

    # 4️⃣ Log conversation in DB
    if user_id:
        conv = db.Conversation(
            user_id=user_id,
            message=text,
            emotion=emotions[0][0] if emotions else None,
            distortion=distortions[0][0] if distortions else None,
            suggestion='||'.join(suggestions)
        )
        session.add(conv)
        session.commit()
        session.refresh(conv)

    elif session_id:
        sess = session.get(db.Session, session_id)
        if not sess:
            sess = db.Session(session_id=session_id)
            session.add(sess)
            session.commit()
        conv = db.Conversation(
            session_id=session_id,
            message=text,
            emotion=emotions[0][0] if emotions else None,
            distortion=distortions[0][0] if distortions else None,
            suggestion='||'.join(suggestions)
        )
        session.add(conv)
        session.commit()
    
    background_tasks.add_task(log_evaluation_db, text, suggestions[0] if suggestions else "", user_id, session_id, session)

    # 5️⃣ Convert chatbot text to speech
    try:
        audio_path = generate_voice_response(suggestions[0] if suggestions else "I hear you. Try talking with a trusted person about how you're feeling.")
        audio_url = f"/get_audio/{os.path.basename(audio_path)}"
    except Exception as e: 
        audio_url = None  # optional fallback if TTS fails

    return {
        "text": text,
        "emotions": emotions,
        "distortions": distortions,
        "suggestion": suggestions,
        "audio_file": audio_url
    }

@app.get("/get_audio/{filename}")
def get_audio(filename: str):
    """
    Serves generated audio files.
    """
    file_path = os.path.join("app/audio_responses", filename)
    if not os.path.exists(file_path):
        return {"error": "Audio file not found"}
    return FileResponse(file_path, media_type="audio/mpeg")