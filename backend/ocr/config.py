
from functools import lru_cache

from pydantic_settings import BaseSettings, SettingsConfigDict


class OCRSettings(BaseSettings):
    model_config = SettingsConfigDict(
        env_prefix="OCR_",
        env_file=".env",
        extra="ignore"
    )

    use_mock: bool = False
    max_upload_mb: int = 8
    min_short_side: int = 300
    max_image_pixels: int = 40_000_000
    warn_low_res_long_side: int = 1000
    work_long_side: int = 2000
    blur_threshold: float = 100.0
    dark_threshold: float = 60.0
    glare_ratio: float = 0.05
    engine: str = "tesseract"
    tesseract_cmd: str | None = None
    variants: str = "gray,clahe,threshold"
    psm_modes: str = "6,11"

    @property
    def max_upload_bytes(self) -> int:
        return self.max_upload_mb * 1024 * 1024

    @property
    def variant_list(self) -> list[str]:
        return [
            v.strip() for v in self.variants.split(",") if v.strip()
        ]

    @property
    def psm_list(self) -> list[int]:
        return [int(x) for x in self.psm_modes.split(",")]


@lru_cache
def get_settings() -> OCRSettings:
    return OCRSettings()
