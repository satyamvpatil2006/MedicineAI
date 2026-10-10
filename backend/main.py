from fastapi import FastAPI

app = FastAPI(
    title="MedicineAI",
    version="0.1.0",
    description="AI-assisted medicine verification and information system",
)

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
