from fastapi import HTTPException

from app.configs.roles import Role
from app.models.dpp import DPP
from app.models.user import User


def ensure_can_view(dpp: DPP, user: User) -> None:
    """Admins can see every DPP; others only published DPPs or their own."""
    if user.role != Role.ADMIN and not dpp.is_published and dpp.owner_id != user.id:
        raise HTTPException(status_code=403, detail="Not authorized to view this unpublished DPP")
