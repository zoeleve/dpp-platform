from datetime import date
from typing import Any, List, Optional

from pydantic import BaseModel, ConfigDict


class PublicLink(BaseModel):
    token: Optional[str] = None
    url: Optional[str] = None


class PublicMatch(BaseModel):
    token: str


class PublicTarget(BaseModel):
    id: int


class PublicEvent(BaseModel):
    """A lifecycle event as strangers see it: the role of who recorded it, not the name,
    and not the notes, which may name suppliers or batches."""
    model_config = ConfigDict(from_attributes=True)

    id: int
    event_type: str
    occurred_on: date
    actor_subrole: Optional[str] = None
    location: Optional[str] = None


class PublicComponent(BaseModel):
    """A part that is itself public. Otherwise a stranger learns only that there is one."""
    role: str
    title: Optional[str] = None
    manufacturer: Optional[Any] = None
    origin: Optional[str] = None
    token: Optional[str] = None


class PublicDocument(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    kind: str
    title: str
    filename: str
    size: int


class PublicDPP(BaseModel):
    title: str
    product_id: str
    manufacturer: Optional[Any] = None
    model_number: Optional[Any] = None
    serial_number: Optional[Any] = None
    production_date: Optional[Any] = None
    description: Optional[Any] = None
    submodels: List[Any] = []
    events: List[PublicEvent] = []
    components: List[PublicComponent] = []
    category: Optional[Any] = None
    documents: List[PublicDocument] = []
    hidden_sections: int = 0
