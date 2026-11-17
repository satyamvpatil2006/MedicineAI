
from typing import Literal

from pydantic import BaseModel, Field, model_validator


class TextField(BaseModel):
    value: str | None = None
    confidence: float = Field(0.0, ge=0.0, le=1.0)

    @model_validator(mode="after")
    def null_means_zero(self):
        if self.value is None:
            self.confidence = 0.0
        return self


class MoneyField(BaseModel):
    value: float | None = None
    currency: str = "INR"
    confidence: float = Field(0.0, ge=0.0, le=1.0)

    @model_validator(mode="after")
    def null_means_zero(self):
        if self.value is None:
            self.confidence = 0.0
        return self


class ExtractedFields(BaseModel):
    brand_name: TextField = Field(default_factory=TextField)
    generic_name: TextField = Field(default_factory=TextField)
    strength: TextField = Field(default_factory=TextField)
    manufacturer: TextField = Field(default_factory=TextField)
    marketed_by: TextField = Field(default_factory=TextField)
    batch_number: TextField = Field(default_factory=TextField)
    manufacturing_date: TextField = Field(default_factory=TextField)
    expiry_date: TextField = Field(default_factory=TextField)
    mrp: MoneyField = Field(default_factory=MoneyField)
    dosage_form: TextField = Field(default_factory=TextField)
    manufacturing_license: TextField = Field(default_factory=TextField)


class ImageSide(BaseModel):
    image_filename: str


class ImageInfo(BaseModel):
    front: ImageSide
    back: ImageSide | None = None


class CodeItem(BaseModel):
    data: str
    format: str
    side: Literal["front", "back"] | None = None


class Codes(BaseModel):
    qr_codes: list[CodeItem] = Field(default_factory=list)
    barcodes: list[CodeItem] = Field(default_factory=list)


class ScanWarning(BaseModel):
    code: str
    message: str
    field: str | None = None


class ScanResult(BaseModel):
    request_id: str
    status: Literal["success", "partial", "failed"]
    image_info: ImageInfo
    extracted_fields: ExtractedFields
    codes: Codes = Field(default_factory=Codes)
    raw_ocr_text: str = ""
    warnings: list[ScanWarning] = Field(default_factory=list)


class ErrorDetail(BaseModel):
    code: str
    message: str


class ErrorResponse(BaseModel):
    request_id: str
    status: Literal["failed"] = "failed"
    error: ErrorDetail
