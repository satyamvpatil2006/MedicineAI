from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field


class TransferCreate(BaseModel):
    from_pharmacy_id: int = Field(gt=0)
    to_pharmacy_id: int = Field(gt=0)
    medicine_id: str = Field(min_length=1, max_length=100)
    quantity: int = Field(gt=0)
    note: str | None = Field(default=None, max_length=500)


class TransferResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    from_pharmacy_id: int
    to_pharmacy_id: int
    medicine_id: str
    quantity: int
    status: str
    note: str | None
    created_at: datetime
    resolved_at: datetime | None
