
import pytest
from sqlalchemy import create_engine, select
from sqlalchemy.orm import Session
from sqlalchemy.pool import StaticPool

from backend.inventory.database import Base
from backend.inventory.models import InventoryItem, Pharmacy, StockMovement
from backend.inventory.schemas import InventoryUpsert, PharmacyCreate
from backend.inventory import service


@pytest.fixture
def db():
    # In-memory SQLite keeps tests isolated from your development database.
    # SQLite supports the basic CRUD and constraint checks used here.
    engine = create_engine(
        "sqlite://",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    Base.metadata.create_all(engine)

    with Session(engine) as session:
        yield session

    engine.dispose()


def make_pharmacy(db):
    return service.create_pharmacy(
        db,
        PharmacyCreate(
            name="Test Pharmacy",
            address="123 Test Road",
            city="Bengaluru",
        ),
    )


def test_create_pharmacy(db):
    pharmacy = make_pharmacy(db)

    assert pharmacy.id is not None
    assert pharmacy.name == "Test Pharmacy"
    assert pharmacy.is_active is True


def test_upsert_inventory(db):
    pharmacy = make_pharmacy(db)

    item = service.upsert_inventory(
        db,
        pharmacy.id,
        InventoryUpsert(medicine_id="TEST-MED-001", quantity=10),
    )

    assert item.quantity == 10
    assert item.medicine_id == "TEST-MED-001"

    updated = service.upsert_inventory(
        db,
        pharmacy.id,
        InventoryUpsert(medicine_id="TEST-MED-001", quantity=7),
    )

    assert updated.id == item.id
    assert updated.quantity == 7


def test_change_stock_records_movement(db):
    pharmacy = make_pharmacy(db)

    item = service.upsert_inventory(
        db,
        pharmacy.id,
        InventoryUpsert(medicine_id="TEST-MED-002", quantity=10),
    )

    updated = service.change_stock(
        db,
        pharmacy.id,
        "TEST-MED-002",
        -3,
        reason="sale",
        note="Test sale",
    )

    assert updated.id == item.id
    assert updated.quantity == 7

    movement = db.scalar(
        select(StockMovement).where(
            StockMovement.inventory_item_id == item.id
        )
    )

    assert movement is not None
    assert movement.quantity_change == -3
    assert movement.reason == "sale"
    assert movement.note == "Test sale"


def test_stock_cannot_go_negative(db):
    pharmacy = make_pharmacy(db)

    service.upsert_inventory(
        db,
        pharmacy.id,
        InventoryUpsert(medicine_id="TEST-MED-003", quantity=2),
    )

    with pytest.raises(ValueError, match="Insufficient stock"):
        service.change_stock(
            db,
            pharmacy.id,
            "TEST-MED-003",
            -5,
            reason="sale",
        )

    item = db.scalar(
        select(InventoryItem).where(
            InventoryItem.pharmacy_id == pharmacy.id,
            InventoryItem.medicine_id == "TEST-MED-003",
        )
    )

    assert item.quantity == 2


def test_negative_inventory_quantity_rejected():
    with pytest.raises(ValueError):
        InventoryUpsert(medicine_id="TEST-MED-004", quantity=-1)
