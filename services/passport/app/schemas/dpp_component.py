from typing import Any, List, Optional

from pydantic import BaseModel, Field, field_validator


class ComponentCreate(BaseModel):
    child_id: int
    role: str = Field(..., max_length=100)

    @field_validator("role")
    @classmethod
    def role_is_not_blank(cls, value):
        if not value.strip():
            raise ValueError("Say what this component is, for example Motor")
        return value.strip()


class LinkedPassport(BaseModel):
    """The other end of a link. Only the role is filled in when the reader may not see it."""
    link_id: int
    role: str
    dpp_id: Optional[int] = None
    title: Optional[str] = None
    product_id: Optional[str] = None
    manufacturer: Optional[Any] = None
    origin: Optional[str] = None


class Components(BaseModel):
    components: List[LinkedPassport] = []
    used_in: List[LinkedPassport] = []
    can_manage: bool = False
