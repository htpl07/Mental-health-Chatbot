# import_embeddings.py
from sentence_transformers import SentenceTransformer
from app.db import SessionLocal, KnowledgeBase, CopingEmbedding
import json

MODEL_NAME = "all-MiniLM-L6-v2"  # chosen model (384 dim)
embedder = SentenceTransformer(MODEL_NAME)

def main():
    session = SessionLocal()
    try:
        # load all rows from existing knowledge_base
        rows = session.query(KnowledgeBase).all()
        count = 0
        for row in rows:
            emotion = row.emotion
            distortion = row.distortion
            suggestions = row.suggestions or []
            for s in suggestions:
                text = s if isinstance(s, str) else s.get("text", "")
                prompt_template = None
                # skip duplicates
                exists = session.query(CopingEmbedding).filter_by(text=text).first()
                if exists:
                    continue
                emb = embedder.encode(text, convert_to_numpy=True).astype("float32")
                # insert
                rec = CopingEmbedding(
                    emotion=emotion,
                    distortion=distortion,
                    topic=None,
                    text=text,
                    embedding=emb.tolist(),  # SQLAlchemy/pq can accept list for vector param
                    prompt_template=prompt_template
                )
                session.add(rec)
                count += 1
        session.commit()
        print("✅ Imported", count, "suggestions into coping_embeddings")
    except Exception as e:
        session.rollback()
        print("❌ Error:", e)
    finally:
        session.close()

if __name__ == "__main__":
    main()
