from sqlalchemy import select
from sqlalchemy.orm import Session

from backend.inventory.models import InventoryItem, Pharmacy, StockMovement
from backend.inventory.schemas import InventoryUpsert, PharmacyCreate


def create_pharmacy(
    db: Session,
    data: PharmacyCreate,
    owner_id: int | None = None,
) -> Pharmacy:
    pharmacy = Pharmacy(owner_id=owner_id, **data.model_dump())
    db.add(pharmacy)
    db.commit()
    db.refresh(pharmacy)
    return pharmacy


def get_pharmacy(db: Session, pharmacy_id: int) -> Pharmacy | None:
    return db.get(Pharmacy, pharmacy_id)


def list_pharmacies(db: Session, city: str | None = None) -> list[Pharmacy]:
    statement = select(Pharmacy).where(Pharmacy.is_active.is_(True))

    if city:
        statement = statement.where(Pharmacy.city.ilike(city.strip()))

    statement = statement.order_by(Pharmacy.name)
    return list(db.scalars(statement).all())


def get_inventory(
    db: Session, pharmacy_id: int
) -> list[InventoryItem]:
    statement = (
        select(InventoryItem)
        .join(Pharmacy, InventoryItem.pharmacy_id == Pharmacy.id)
        .where(
            InventoryItem.pharmacy_id == pharmacy_id,
            Pharmacy.is_active.is_(True),
        )
        .order_by(InventoryItem.medicine_id)
    )
    return list(db.scalars(statement).all())


def upsert_inventory(
    db: Session, pharmacy_id: int, data: InventoryUpsert
) -> InventoryItem:
    pharmacy = db.get(Pharmacy, pharmacy_id)

    if pharmacy is None or not pharmacy.is_active:
        raise ValueError("Pharmacy not found or inactive.")

    statement = select(InventoryItem).where(
        InventoryItem.pharmacy_id == pharmacy_id,
        InventoryItem.medicine_id == data.medicine_id,
    )
    item = db.scalar(statement)

    if item is None:
        item = InventoryItem(
            pharmacy_id=pharmacy_id,
            medicine_id=data.medicine_id,
            quantity=data.quantity,
            is_available=data.is_available,
        )
        db.add(item)
    else:
        item.quantity = data.quantity
        item.is_available = data.is_available

    try:
        db.commit()
        db.refresh(item)
    except Exception:
        db.rollback()
        raise

    return item



def change_stock(
    db: Session,
    pharmacy_id: int,
    medicine_id: str,
    quantity_change: int,
    reason: str,
    note: str | None = None,
) -> InventoryItem:
    """Change stock and record the movement in the same transaction."""
    allowed_reasons = {"restock", "sale", "removal", "correction"}

    if reason not in allowed_reasons:
        raise ValueError("Invalid stock movement reason.")

    if quantity_change == 0:
        raise ValueError("Stock change must not be zero.")

    if reason == "restock" and quantity_change < 0:
        raise ValueError("Restock must increase stock.")

    if reason in {"sale", "removal"} and quantity_change > 0:
        raise ValueError("Sale or removal must decrease stock.")

    statement = (
        select(InventoryItem)
        .where(
            InventoryItem.pharmacy_id == pharmacy_id,
            InventoryItem.medicine_id == medicine_id,
        )
        .with_for_update()
    )
    item = db.scalar(statement)

    if item is None:
        raise ValueError("Inventory item not found.")

    pharmacy = db.get(Pharmacy, pharmacy_id)
    if pharmacy is None or not pharmacy.is_active:
        raise ValueError("Pharmacy not found or inactive.")

    new_quantity = item.quantity + quantity_change
    if new_quantity < 0:
        raise ValueError("Insufficient stock for this change.")

    try:
        item.quantity = new_quantity
        item.is_available = new_quantity > 0

        movement = StockMovement(
            inventory_item_id=item.id,
            quantity_change=quantity_change,
            reason=reason,
            note=note,
        )
        db.add(movement)
        db.commit()
        db.refresh(item)
    except Exception:
        db.rollback()
        raise

    return item


def list_stock_movements(db: Session, pharmacy_id: int) -> list[StockMovement]:
    statement = (
        select(StockMovement)
        .join(InventoryItem, StockMovement.inventory_item_id == InventoryItem.id)
        .where(InventoryItem.pharmacy_id == pharmacy_id)
        .order_by(StockMovement.created_at.desc())
    )
    return list(db.scalars(statement).all())

