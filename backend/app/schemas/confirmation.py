from pydantic import BaseModel, ConfigDict, Field

from app.core.status import ConfirmationAction


class ConfirmationCreate(BaseModel):
    model_config = ConfigDict(extra="forbid")

    action: ConfirmationAction
    user_id: str = Field(min_length=8, max_length=128, pattern=r"^[A-Za-z0-9._:-]+$")
