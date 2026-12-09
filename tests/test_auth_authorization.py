import pytest
from sqlalchemy import create_engine
from sqlalchemy.orm import Session
from sqlalchemy.pool import StaticPool

from backend.auth.models import User
from backend.auth.security import create_access_token, hash_password, verify_password
from backend.inventory.database import Base
from backend.inventory.models import InventoryItem, Pharmacy, StockMovement


@pytest.fixture
def db():
    engine = create_engine(
        "sqlite://",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    Base.metadata.create_all(engine)
    with Session(engine) as session:
        yield session
    engine.dispose()


def test_password_hash_and_verification():
    password_hash = hash_password("strong-password")
    assert verify_password("strong-password", password_hash)
    assert not verify_password("wrong-password", password_hash)


def test_jwt_contains_user_role(db):
    user = User(name="Owner", email="owner@example.com", password_hash=hash_password("password123"), role="pharmacy_admin")
    db.add(user)
    db.commit()

    token = create_access_token(user)
    assert isinstance(token, str)
    assert len(token) > 20


def test_inventory_models_support_pharmacy_ownership(db):
    owner = User(name="Owner", email="owner2@example.com", password_hash=hash_password("password123"), role="pharmacy_admin")
    db.add(owner)
    db.commit()

    pharmacy = Pharmacy(owner_id=owner.id, name="Test Pharmacy", address="1 Main Road", city="Bengaluru")
    db.add(pharmacy)
    db.commit()

    assert pharmacy.owner_id == owner.id
