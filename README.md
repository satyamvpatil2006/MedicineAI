# MedicineAI

AI-assisted medicine authenticity screening, medicine identification, RAG-based medicine information, and pharma network/inventory system.

## Current stack

- Backend: Python + FastAPI
- Vision: Gemini API (initially)
- OCR: PaddleOCR (local)
- Embeddings: BAAI/bge-small-en-v1.5
- Vector DB: FAISS
- RAG: Custom retrieval pipeline
- Verification: Custom evidence/rules engine
- Report: Gemini API (initially)
- Frontend: To be added in a later step

## Build order

1. Verify Python environment
2. Add and inspect the 250K medicine dataset
3. Clean/normalize medicine data
4. Build embeddings + FAISS
5. Build RAG retrieval
6. Add medicine information generation
7. Add PaddleOCR
8. Add vision analysis
9. Build medicine identification
10. Build verification engine
11. Add counterfeit/anomaly model
12. Add report generation
13. Build pharma network/inventory
14. Connect frontend
15. Test and polish

## Important

Do not put API keys in source code. Use `.env`.
Do not treat an AI screening result as laboratory/manufacturer authentication.

## Running

```
pip install -r requirements.txt          # also install Tesseract OCR on your system
cp .env.example .env                     # set DATABASE_URL and JWT_SECRET_KEY
uvicorn backend.main:app --reload        # backend  -> http://127.0.0.1:8000
cd frontend && npm install && npm run dev  # frontend -> http://localhost:5173
```

To enable medicine identification, put `indian_pharma_data.csv` in
`backend/data/raw/` and run `python -m scripts.build_index`.

Pipeline stages with no implementation yet (vision, verification,
counterfeit model, report) are shown as **NOT YET DONE** in the frontend.
