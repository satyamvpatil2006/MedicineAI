from datetime import datetime, timezone

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select
from sqlalchemy.orm import Session

from backend.auth.models import User
from backend.auth.security import require_pharmacy_admin
from backend.inventory.database import get_db
from backend.inventory.models import InventoryItem, Pharmacy
from backend.inventory.service import change_stock
from backend.network.models import StockTransfer
from backend.network.schemas import TransferCreate, TransferResponse

router = APIRouter(prefix="/network", tags=["Pharmacy Network"])


def owned_pharmacy(db: Session, pharmacy_id: int, user: User) -> Pharmacy:
    pharmacy = db.get(Pharmacy, pharmacy_id)
    if pharmacy is None or not pharmacy.is_active:
        raise HTTPException(status_code=404, detail="Pharmacy not found")
    if pharmacy.owner_id != user.id:
        raise HTTPException(status_code=403, detail="You do not manage this pharmacy")
    return pharmacy


@router.get("/pharmacies", response_model=list[dict])
def participating_pharmacies(db: Session = Depends(get_db)):
    pharmacies = db.scalars(
        select(Pharmacy).where(Pharmacy.is_active.is_(True), Pharmacy.is_verified.is_(True)).order_by(Pharmacy.name)
    ).all()
    return [
        {
            "id": pharmacy.id,
            "name": pharmacy.name,
            "address": pharmacy.address,
            "city": pharmacy.city,
            "latitude": pharmacy.latitude,
            "longitude": pharmacy.longitude,
        }
        for pharmacy in pharmacies
    ]


@router.post("/transfers/request", response_model=TransferResponse, status_code=201)
def request_transfer(
    data: TransferCreate,
    db: Session = Depends(get_db),
    user: User = Depends(require_pharmacy_admin),
):
    if data.from_pharmacy_id == data.to_pharmacy_id:
        raise HTTPException(status_code=400, detail="Source and destination pharmacies must differ")

    owned_pharmacy(db, data.from_pharmacy_id, user)
    source = db.get(Pharmacy, data.from_pharmacy_id)
    destination = db.get(Pharmacy, data.to_pharmacy_id)
    if destination is None or not destination.is_active:
        raise HTTPException(status_code=404, detail="Destination pharmacy not found")

    source_stock = db.scalar(
        select(InventoryItem).where(
            InventoryItem.pharmacy_id == data.from_pharmacy_id,
            InventoryItem.medicine_id == data.medicine_id,
        )
    )
    if source_stock is None or source_stock.quantity < data.quantity:
        raise HTTPException(status_code=400, detail="Insufficient source pharmacy stock")

    transfer = StockTransfer(**data.model_dump(), status="pending")
    db.add(transfer)
    db.commit()
    db.refresh(transfer)
    return transfer


@router.post("/transfers/{transfer_id}/approve", response_model=TransferResponse)
def approve_transfer(
    transfer_id: int,
    db: Session = Depends(get_db),
    user: User = Depends(require_pharmacy_admin),
):
    transfer = db.get(StockTransfer, transfer_id)
    if transfer is None:
        raise HTTPException(status_code=404, detail="Transfer not found")
    if transfer.status != "pending":
        raise HTTPException(status_code=409, detail="Transfer is already resolved")

    owned_pharmacy(db, transfer.to_pharmacy_id, user)

    try:
        change_stock(db, transfer.from_pharmacy_id, transfer.medicine_id, -transfer.quantity, "removal", f"Network transfer #{transfer.id}")
        change_stock(db, transfer.to_pharmacy_id, transfer.medicine_id, transfer.quantity, "restock", f"Network transfer #{transfer.id}")
        transfer.status = "approved"
        transfer.resolved_at = datetime.now(timezone.utc)
        db.commit()
        db.refresh(transfer)
    except Exception:
        db.rollback()
        raise

    return transfer


@router.post("/transfers/{transfer_id}/reject", response_model=TransferResponse)
def reject_transfer(
    transfer_id: int,
    db: Session = Depends(get_db),
    user: User = Depends(require_pharmacy_admin),
):
    transfer = db.get(StockTransfer, transfer_id)
    if transfer is None:
        raise HTTPException(status_code=404, detail="Transfer not found")
    if transfer.status != "pending":
        raise HTTPException(status_code=409, detail="Transfer is already resolved")

    owned_pharmacy(db, transfer.to_pharmacy_id, user)
    transfer.status = "rejected"
    transfer.resolved_at = datetime.now(timezone.utc)
    db.commit()
    db.refresh(transfer)
    return transfer


@router.get("/transfers", response_model=list[TransferResponse])
def list_transfers(
    db: Session = Depends(get_db),
    user: User = Depends(require_pharmacy_admin),
):
    pharmacy_ids = [row.id for row in db.scalars(select(Pharmacy.id).where(Pharmacy.owner_id == user.id)).all()]
    if not pharmacy_ids:
        return []

    transfers = db.scalars(
        select(StockTransfer)
        .where((StockTransfer.from_pharmacy_id.in_(pharmacy_ids)) | (StockTransfer.to_pharmacy_id.in_(pharmacy_ids)))
        .order_by(StockTransfer.created_at.desc())
    ).all()
    return list(transfers)
