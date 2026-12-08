from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy import select
from sqlalchemy.orm import Session

from backend.auth.models import User
from backend.auth.security import require_pharmacy_admin
from backend.inventory.database import get_db
from backend.inventory.models import Pharmacy
from backend.inventory.schemas import (
    InventoryResponse,
    InventoryUpsert,
    PharmacyCreate,
    PharmacyResponse,
    StockChange,
    StockMovementResponse,
)
from backend.inventory import service

router = APIRouter(prefix="/inventory", tags=["Pharmacy Inventory"])


def require_owned_pharmacy(
    pharmacy_id: int,
    db: Session,
    current_user: User,
):
    pharmacy = service.get_pharmacy(db, pharmacy_id)
    if pharmacy is None or not pharmacy.is_active:
        raise HTTPException(status_code=404, detail="Pharmacy not found")
    if pharmacy.owner_id != current_user.id:
        raise HTTPException(status_code=403, detail="You do not manage this pharmacy")
    return pharmacy


@router.get("/pharmacies/mine", response_model=list[PharmacyResponse])
def list_my_pharmacies(
    db: Session = Depends(get_db),
    current_user: User = Depends(require_pharmacy_admin),
):
    pharmacies = db.scalars(
        select(Pharmacy)
        .where(Pharmacy.owner_id == current_user.id, Pharmacy.is_active.is_(True))
        .order_by(Pharmacy.name)
    ).all()
    return list(pharmacies)


@router.get("/pharmacies", response_model=list[PharmacyResponse])
def list_pharmacies(
    city: str | None = Query(default=None, min_length=2, max_length=100),
    db: Session = Depends(get_db),
):
    return service.list_pharmacies(db, city)


@router.get(
    "/pharmacies/{pharmacy_id}",
    response_model=PharmacyResponse,
)
def get_pharmacy(pharmacy_id: int, db: Session = Depends(get_db)):
    pharmacy = service.get_pharmacy(db, pharmacy_id)

    if pharmacy is None or not pharmacy.is_active:
        raise HTTPException(status_code=404, detail="Pharmacy not found")

    return pharmacy


@router.get(
    "/pharmacies/{pharmacy_id}/stock",
    response_model=list[InventoryResponse],
)
def get_pharmacy_stock(pharmacy_id: int, db: Session = Depends(get_db)):
    pharmacy = service.get_pharmacy(db, pharmacy_id)

    if pharmacy is None or not pharmacy.is_active:
        raise HTTPException(status_code=404, detail="Pharmacy not found")

    return service.get_inventory(db, pharmacy_id)


@router.post(
    "/pharmacies",
    response_model=PharmacyResponse,
    status_code=201,
)
def create_pharmacy(
    data: PharmacyCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_pharmacy_admin),
):
    return service.create_pharmacy(db, data, owner_id=current_user.id)


@router.put(
    "/pharmacies/{pharmacy_id}/stock",
    response_model=InventoryResponse,
)
def upsert_stock(
    pharmacy_id: int,
    data: InventoryUpsert,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_pharmacy_admin),
):
    require_owned_pharmacy(pharmacy_id, db, current_user)
    try:
        return service.upsert_inventory(db, pharmacy_id, data)
    except ValueError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc


@router.post(
    "/pharmacies/{pharmacy_id}/stock/{medicine_id}/change",
    response_model=InventoryResponse,
)
def change_stock(
    pharmacy_id: int,
    medicine_id: str,
    data: StockChange,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_pharmacy_admin),
):
    require_owned_pharmacy(pharmacy_id, db, current_user)
    try:
        return service.change_stock(
            db,
            pharmacy_id,
            medicine_id,
            data.quantity_change,
            data.reason,
            data.note,
        )
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


@router.get(
    "/pharmacies/{pharmacy_id}/movements",
    response_model=list[StockMovementResponse],
)
def list_movements(
    pharmacy_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_pharmacy_admin),
):
    require_owned_pharmacy(pharmacy_id, db, current_user)
    return service.list_stock_movements(db, pharmacy_id)
