# app/vector_search.py
from sentence_transformers import SentenceTransformer
from sqlalchemy import text
from app.db import SessionLocal
import json

MODEL_NAME = "BAAI/bge-small-en-v1.5"
embedder = SentenceTransformer(MODEL_NAME)

def search_coping_embeddings(query: str, top_k: int = 5):
    """
    Returns list of dicts: [{'id':..., 'text':..., 'emotion':..., 'distortion':..., 'score':...}, ...]
    Uses pgvector <-> operator (distance). Lower is better.
    """
    session = SessionLocal()
    try:
        # Encode query to vector
        q_emb = embedder.encode([query], convert_to_numpy=True)[0]
        
        # Convert to a Postgres vector literal
        # Example: '[0.1, 0.2, 0.3]'
        q_vec_str = "[" + ",".join(map(str, q_emb)) + "]"

        # Use the pgvector syntax explicitly ::vector
        sql = text("""
            SELECT id, text, emotion, distortion, prompt_template, 
                  embedding <-> CAST(:vec AS vector) AS distance
            FROM coping_embeddings
            ORDER BY distance
            LIMIT :k
            """)


        res = session.execute(sql, {"vec": q_vec_str, "k": top_k}).fetchall()
        out = []
        for row in res:
            out.append({
                "id": row[0],
                "text": row[1],
                "emotion": row[2],
                "distortion": row[3],
                "prompt_template": row[4],
                "score": float(row[5])
            })
        return out
    finally:
        session.close()
