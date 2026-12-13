from datetime import date, datetime
from typing import Any, List, Literal, Optional

from pydantic import BaseModel, ConfigDict, Field, field_validator

# Entries people record by hand. The rest are written by the service itself.
LifecycleType = Literal["production", "transport", "repair", "recycling", "inspection", "note"]


class DPPEventCreate(BaseModel):
    event_type: LifecycleType
    occurred_on: Optional[date] = None
    location: Optional[str] = Field(None, max_length=200)
    description: Optional[str] = Field(None, max_length=2000)

    @field_validator("occurred_on")
    @classmethod
    def not_in_the_future(cls, value):
        if value and value > date.today():
            raise ValueError("The date cannot be in the future.")
        return value


class FieldChange(BaseModel):
    field: str
    old: Any = None
    new: Any = None


class DPPEventResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    event_type: str
    occurred_on: date
    recorded_at: datetime
    actor_name: str
    actor_subrole: Optional[str] = None
    location: Optional[str] = None
    description: Optional[str] = None
    changes: Optional[List[FieldChange]] = None


class DPPHistory(BaseModel):
    events: List[DPPEventResponse]
    can_add: List[str]  # entry types the caller may record on this passport
