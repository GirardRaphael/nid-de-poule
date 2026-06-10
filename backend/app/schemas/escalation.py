from typing import Literal

from pydantic import BaseModel, ConfigDict, Field


class EscalationCreate(BaseModel):
    model_config = ConfigDict(extra="forbid")

    sent_to: str | None = Field(default=None, max_length=200)


class EscalationUpdate(BaseModel):
    model_config = ConfigDict(extra="forbid")

    delivery_status: Literal["pending", "sent", "failed"] | None = None
    acknowledgement_status: Literal["unacknowledged", "acknowledged", "resolved"] | None = None
    follow_up_required: bool | None = None
    sent_to: str | None = Field(default=None, max_length=200)
