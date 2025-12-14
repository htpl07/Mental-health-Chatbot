# app/db.py
# SQLAlchemy database setup and models

import os
from sqlalchemy import create_engine, Column, Integer, String, DateTime, JSON, Text, ForeignKey
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import sessionmaker, relationship
from datetime import datetime
from dotenv import load_dotenv

load_dotenv()
DATABASE_URL = os.getenv("DATABASE_URL") or "sqlite:///./chatbot.db"

engine = create_engine(DATABASE_URL, echo=False, connect_args={"check_same_thread": False} if DATABASE_URL.startswith("sqlite") else {})
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
Base = declarative_base()

class User(Base):
    __tablename__ = "users"
    user_id = Column(Integer, primary_key=True, index=True)
    username = Column(String(50), unique=True, nullable=False)
    email = Column(String(100), unique=True, nullable=False)
    password_hash = Column(String, nullable=False)
    created_at = Column(DateTime, default=datetime.utcnow)
    conversations = relationship("Conversation", back_populates="user")

class Session(Base):
    __tablename__ = "sessions"
    session_id = Column(String(36), primary_key=True)
    created_at = Column(DateTime, default=datetime.utcnow)
    user_id = Column(Integer, ForeignKey("users.user_id"), nullable=True)
    conversations = relationship("Conversation", back_populates="session")

class Conversation(Base):
    __tablename__ = "conversations"
    convo_id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.user_id"), nullable=True)
    session_id = Column(String(36), ForeignKey("sessions.session_id"), nullable=True)
    message = Column(Text, nullable=False)
    emotion = Column(String(100), nullable=True)
    distortion = Column(String(200), nullable=True)
    suggestion = Column(Text, nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow)

    user = relationship("User", back_populates="conversations")
    session = relationship("Session", back_populates="conversations")

class EmotionTrend(Base):
    __tablename__ = "emotion_trends"
    trend_id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, nullable=False)
    period_start = Column(DateTime, nullable=False)
    period_end = Column(DateTime, nullable=False)
    emotion_counts = Column(JSON)
    dominant_emotion = Column(String(50))
    created_at = Column(DateTime, default=datetime.utcnow)

class EvaluationLog(Base):
    __tablename__ = "evaluation_logs"

    eval_id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, nullable=True)               # user id if logged in
    session_id = Column(String(36), nullable=True)         # guest session if any
    user_text = Column(Text, nullable=False)
    generated_text = Column(Text, nullable=False)
    suggestion_alignment = Column(String(10), nullable=True)
    emotion_uplift_score = Column(String(10), nullable=True)
    empathy_helpfulness_score = Column(String(10), nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow)

class KnowledgeBase(Base):
    __tablename__ = "knowledge_base"

    id = Column(Integer, primary_key=True, index=True)
    suggestions = Column(JSON, nullable=False)
    emotion = Column(String(100), nullable=True)   # e.g., sadness, anxiety
    distortion = Column(String(200), nullable=True) # e.g., personalization

    created_at = Column(DateTime, default=datetime.utcnow)

# pgvector model for RAG embeddings (one suggestion per row)
from sqlalchemy.dialects.postgresql import ARRAY
try:
    from sqlalchemy.dialects.postgresql import DOUBLE_PRECISION
    from sqlalchemy import LargeBinary
    from sqlalchemy.types import UserDefinedType
    class VECTOR(UserDefinedType):
        def __init__(self, dim):
            self.dim = dim
        def get_col_spec(self, **kw):
            return f"vector({self.dim})"
except Exception:
    VECTOR = None

class CopingEmbedding(Base):
    __tablename__ = "coping_embeddings"

    id = Column(Integer, primary_key=True, index=True)
    emotion = Column(String(50), nullable=True)
    distortion = Column(String(200), nullable=True)
    topic = Column(String(100), nullable=True)
    text = Column(Text, nullable=False)
    # vector column for pgvector (384 dim)
    embedding = Column(VECTOR(384))
    prompt_template = Column(Text, nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow)


# Create tables
Base.metadata.create_all(bind=engine)
