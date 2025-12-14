1. Create a Python virtual environment and activate it:
   python -m venv venv
   source venv/bin/activate   # mac/linux
   venv\Scripts\activate    # windows

2. Install dependencies
   pip install -r requirements.txt

3. Set environment variable DATABASE_URL to point to your Postgres DB used in DBeaver, e.g:
   export DATABASE_URL=postgresql://username:password@localhost:5432/your_db
   # windows (powershell): $env:DATABASE_URL = "postgresql://user:pass@host:5432/db"

4. Put your fine-tuned emotion model files under ../emotion_detection_model/ (relative to app/)
   Required: best_model.pt and label_names.json and tokenizer files produced by HF tokenizer.

5. Start the server
   uvicorn app.main:app --reload --port 8000

6. Open http://127.0.0.1:8000/docs to use Swagger UI
