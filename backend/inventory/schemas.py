from datetime import datetime
from pydantic import BaseModel, ConfigDict, Field


class PharmacyCreate(BaseModel):
    name: str = Field(min_length=2, max_length=200)
    address: str = Field(min_length=3, max_length=500)
    city: str = Field(min_length=2, max_length=100)
    phone: str | None = Field(default=None, max_length=30)
    registration_number: str | None = Field(default=None, max_length=100)
    latitude: float | None = None
    longitude: float | None = None


class PharmacyResponse(PharmacyCreate):
    model_config = ConfigDict(from_attributes=True)

    id: int
    is_active: bool
    is_verified: bool


class InventoryUpsert(BaseModel):
    medicine_id: str = Field(min_length=1, max_length=100)
    quantity: int = Field(ge=0)
    is_available: bool = True


class InventoryResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    pharmacy_id: int
    medicine_id: str
    quantity: int
    is_available: bool


class StockChange(BaseModel):
    quantity_change: int = Field(description="Positive to add stock; negative to reduce stock.")
    reason: str = Field(pattern=r"^(restock|sale|removal|correction)$")
    note: str | None = Field(default=None, max_length=500)


class StockMovementResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    inventory_item_id: int
    quantity_change: int
    reason: str
    note: str | None
    created_at: datetime
