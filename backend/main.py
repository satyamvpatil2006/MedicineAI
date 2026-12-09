from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from backend.auth import models as auth_models  # noqa: F401
from backend.auth.routes import router as auth_router
from backend.auth.security import get_current_user
from backend.api.medicine import router as medicine_router
from backend.api.pipeline import router as pipeline_router
from backend.api.vision import router as vision_router
from backend.inventory.database import Base, engine
from backend.inventory import models as inventory_models  # noqa: F401
from backend.inventory.routes import router as inventory_router
from backend.network import models as network_models  # noqa: F401
from backend.network.routes import router as network_router
from backend.ocr.router import get_current_user_stub, router as ocr_router

app = FastAPI(
    title="MedicineAI",
    version="0.1.0",
    description="AI-assisted medicine verification and information system",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://127.0.0.1:5173", "http://localhost:5173"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(auth_router)
app.include_router(ocr_router)
app.include_router(inventory_router)
app.include_router(network_router)
app.include_router(medicine_router)
app.include_router(pipeline_router)
app.include_router(vision_router)

# The OCR router ships with a temporary auth stub; use the real auth.
app.dependency_overrides[get_current_user_stub] = get_current_user


@app.on_event("startup")
def initialize_database():
    Base.metadata.create_all(bind=engine)


@app.get("/")
def root():
    return {
        "project": "MedicineAI",
        "status": "online",
        "message": "Backend scaffold is running.",
    }


@app.get("/health")
def health():
    return {"status": "healthy"}
