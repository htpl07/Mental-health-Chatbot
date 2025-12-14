# app/schemas.py
from pydantic import BaseModel, EmailStr
from typing import Optional, List, Any, Tuple
from datetime import datetime

class PredictRequest(BaseModel):
    text: str
    user_id: Optional[int] = None
    session_id: Optional[str] = None

class PredictResponse(BaseModel):
    text: str
    emotions: List[Any]
    distortions: List[Any]
    suggestion: List[str]
    session_id: Optional[str] = None

class SignupRequest(BaseModel):
    username: str
    email: EmailStr
    password: str

class LoginRequest(BaseModel):
    username: str
    password: str

class HistoryItem(BaseModel):
    convo_id: int
    text: str
    emotions: Any
    distortion: Any
    suggestion: Any
    created_at: datetime

class VoicePredictRequest(BaseModel):
    user_id: Optional[int] = None
    session_id: Optional[str] = None
    # Base64 string of the audio file
    audio_base64: str
    # Mime type of the audio (e.g., 'audio/mp3', 'audio/wav', 'audio/flac')
    mime_type: str

class VoicePredictResponse(BaseModel):
    transcribed_text: str
    response_text: str
    # Base64 string of the audio response (PCM/WAV data)
    response_audio_base64: str
    emotions: List[Tuple[str, float]]
    distortions: List[Tuple[str, float]]
    suggestion: List[str]