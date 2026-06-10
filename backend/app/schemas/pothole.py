from pydantic import BaseModel, ConfigDict, Field, HttpUrl, field_validator

from app.core.status import PotholeStatus


class PotholeCreate(BaseModel):
    model_config = ConfigDict(extra="forbid")

    latitude: float = Field(ge=-90, le=90)
    longitude: float = Field(ge=-180, le=180)
    road_name: str = Field(min_length=1, max_length=160)
    city: str = Field(min_length=1, max_length=120)
    severity_label: str = Field(min_length=1, max_length=80)
    severity_score: int = Field(ge=1, le=5)
    width_cm: float | None = Field(default=None, ge=0, le=1000)
    depth_cm: float | None = Field(default=None, ge=0, le=500)
    description: str | None = Field(default=None, max_length=1000)
    image_url: HttpUrl | None = None
    immediate_risk: bool = False
    vehicle_damage_risk: bool = False

    @field_validator("road_name", "city", "severity_label")
    @classmethod
    def normalize_required_text(cls, value: str) -> str:
        return " ".join(value.split())

    @field_validator("description")
    @classmethod
    def normalize_optional_text(cls, value: str | None) -> str | None:
        if value is None:
            return None
        normalized = " ".join(value.split())
        return normalized or None


class PotholeStatusUpdate(BaseModel):
    model_config = ConfigDict(extra="forbid")

    status: PotholeStatus
