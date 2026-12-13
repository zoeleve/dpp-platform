"""History of a passport: automatic change records and lifecycle events."""
from datetime import date

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.database_postgre import get_db
from app.models.dpp import DPP
from app.models.dpp_event import DPPEvent
from app.models.user import User
from app.schemas.dpp_event import DPPEventCreate, DPPEventResponse, DPPHistory
from app.utils.auth import require_writer
from app.utils.dpp_access import ensure_can_view
from app.utils.history import LIFECYCLE_TYPES, allowed_event_types, manages, record
from app.utils.jwt_handler import get_current_active_user

router = APIRouter(prefix="/dpp/json", tags=["DPP History"])

# Edits and withdrawals are the business of whoever manages the passport
PUBLIC_TYPES = LIFECYCLE_TYPES + ["created", "published"]


async def _visible_dpp(dpp_id: int, db: AsyncSession, user: User) -> DPP:
    dpp = await db.get(DPP, dpp_id)
    if not dpp:
        raise HTTPException(status_code=404, detail="DPP not found")
    ensure_can_view(dpp, user)
    return dpp


@router.get("/{dpp_id}/events", response_model=DPPHistory)
async def get_history(
    dpp_id: int,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_active_user),
):
    dpp = await _visible_dpp(dpp_id, db, current_user)

    query = select(DPPEvent).where(DPPEvent.dpp_id == dpp.id)
    if not manages(dpp, current_user):
        query = query.where(DPPEvent.event_type.in_(PUBLIC_TYPES))
    query = query.order_by(DPPEvent.occurred_on.desc(), DPPEvent.recorded_at.desc(), DPPEvent.id.desc())
    events = (await db.execute(query)).scalars().all()

    return DPPHistory(events=events, can_add=allowed_event_types(dpp, current_user))


@router.post("/{dpp_id}/events", response_model=DPPEventResponse, status_code=status.HTTP_201_CREATED)
async def add_event(
    dpp_id: int,
    event: DPPEventCreate,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(require_writer),
):
    dpp = await _visible_dpp(dpp_id, db, current_user)
    if event.event_type not in allowed_event_types(dpp, current_user):
        raise HTTPException(status_code=403, detail="You cannot record this kind of event on this DPP")

    entry = record(
        db, dpp, current_user, event.event_type,
        occurred_on=event.occurred_on or date.today(),
        location=event.location,
        description=event.description,
    )
    await db.commit()
    await db.refresh(entry)
    return entry
