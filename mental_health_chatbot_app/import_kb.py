# import_kb.py
import json
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from app.db import Base, KnowledgeBase, DATABASE_URL

# Load the JSON file
with open("knowledge_base.json", "r") as file:
    kb_data = json.load(file)

# Database setup (same as your app)
engine = create_engine(DATABASE_URL, connect_args={"check_same_thread": False} if DATABASE_URL.startswith("sqlite") else {})
SessionLocal = sessionmaker(bind=engine)
session = SessionLocal()

try:
    for item in kb_data:
        # Check if this combination already exists to avoid duplicates
        existing = session.query(KnowledgeBase).filter_by(
            emotion=item["emotion"],
            distortion=item["distortion"]
        ).first()

        if existing:
            print(f"Skipping existing: {item['emotion']} - {item['distortion']}")
            continue

        kb_entry = KnowledgeBase(
            emotion=item["emotion"],
            distortion=item["distortion"],
            suggestions=item["suggestions"]
        )
        session.add(kb_entry)

    session.commit()
    print("✅ Knowledge Base imported successfully!")

except Exception as e:
    session.rollback()
    print("❌ Error:", e)

finally:
    session.close()
