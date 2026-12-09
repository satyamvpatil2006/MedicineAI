"""Medicine identification API: connects the RAG module to HTTP."""
from pathlib import Path

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field

from backend.auth.models import User
from backend.auth.security import get_current_user

# Same location as backend.rag.vector_store.DEFAULT_INDEX_DIR. Computed here
# so this module does not import torch/faiss just to start the API.
INDEX_DIR = (
    Path(__file__).resolve().parents[2]
    / "backend"
    / "data"
    / "processed"
    / "rag_index"
)

router = APIRouter(prefix="/api/v1/medicine", tags=["medicine"])

_cache: dict = {}
_patched = False


def get_rag():
    """Import the RAG modules lazily (heavy) and cache the loaded index."""
    global _patched
    from backend.rag import matcher, retriever

    if not _patched:
        original = retriever.load_index

        def cached_load_index(index_dir=INDEX_DIR):
            current = Path(index_dir) / "CURRENT"
            if not current.exists():
                return original(index_dir)

            key = (str(index_dir), current.read_text(encoding="utf-8").strip())
            if key not in _cache:
                _cache.clear()
                _cache[key] = original(index_dir)
            return _cache[key]

        retriever.load_index = cached_load_index
        _patched = True

    return retriever, matcher


def index_is_built() -> bool:
    return (INDEX_DIR / "CURRENT").exists()


def rag_unavailable(exc: Exception) -> HTTPException:
    if isinstance(exc, FileNotFoundError):
        detail = (
            "NOT YET DONE: the medicine dataset/index has not been built. "
            "Place indian_pharma_data.csv in backend/data/raw and run "
            "'python -m scripts.build_index'."
        )
    else:
        detail = f"NOT YET DONE: the RAG engine is not available ({exc})."
    return HTTPException(status_code=503, detail=detail)


class SearchRequest(BaseModel):
    query: str = Field(min_length=2, max_length=500)
    top_k: int = Field(default=5, ge=1, le=50)


class MatchRequest(BaseModel):
    query: str = Field(min_length=2, max_length=500)
    top_k: int = Field(default=20, ge=1, le=100)
    expected_brand: str | None = None
    expected_ingredients: str | None = None
    expected_manufacturer: str | None = None
    expected_dosage_form: str | None = None


@router.post("/search")
def search(data: SearchRequest, user: User = Depends(get_current_user)):
    try:
        retriever, _ = get_rag()
        results = retriever.search_medicines(data.query, top_k=data.top_k)
    except (FileNotFoundError, ImportError, OSError) as exc:
        raise rag_unavailable(exc) from exc
    for item in results:
        item.pop("search_text", None)
    return {"results": results}


@router.post("/match")
def match(data: MatchRequest, user: User = Depends(get_current_user)):
    try:
        _, matcher = get_rag()
        results = matcher.match_medicines(
            data.query,
            top_k=data.top_k,
            expected_brand=data.expected_brand,
            expected_ingredients=data.expected_ingredients,
            expected_manufacturer=data.expected_manufacturer,
            expected_dosage_form=data.expected_dosage_form,
        )
    except (FileNotFoundError, ImportError, OSError) as exc:
        raise rag_unavailable(exc) from exc
    for item in results:
        item.pop("search_text", None)
    return {"results": results}
