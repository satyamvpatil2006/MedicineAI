from fastapi import FastAPI
from backend.ocr.router import router as ocr_router

app = FastAPI(
    title="MedicineAI",
    version="0.1.0",
    description="AI-assisted medicine verification and information system",
)

app.include_router(ocr_router)

@app.get("/")
def root():
    return {
        "project": "MedicineAI",
        "status": "online",
        "message": "Backend scaffold is running."
    }

@app.get("/health")
def health():
    return {"status": "healthy"}
