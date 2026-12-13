from datetime import datetime
from typing import List, Literal

from pydantic import BaseModel, ConfigDict

DocumentKind = Literal["declaration", "manual", "certificate", "other"]
Visibility = Literal["public", "professional", "private"]


class DocumentResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    kind: str
    title: str
    visibility: str
    filename: str
    size: int
    uploaded_at: datetime


class Documents(BaseModel):
    documents: List[DocumentResponse] = []
    can_manage: bool = False
