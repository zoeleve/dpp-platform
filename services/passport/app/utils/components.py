"""Reading the links between a product and the products built into it."""
from typing import List, Optional, Tuple

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.dpp import DPP
from app.models.dpp_component import DPPComponent
from app.models.dpp_event import DPPEvent


async def components_of(db: AsyncSession, dpp_id: int) -> List[Tuple[DPPComponent, DPP]]:
    result = await db.execute(
        select(DPPComponent, DPP).join(DPP, DPP.id == DPPComponent.child_id)
        .where(DPPComponent.parent_id == dpp_id).order_by(DPPComponent.id)
    )
    return result.all()


async def parents_of(db: AsyncSession, dpp_id: int) -> List[Tuple[DPPComponent, DPP]]:
    result = await db.execute(
        select(DPPComponent, DPP).join(DPP, DPP.id == DPPComponent.parent_id)
        .where(DPPComponent.child_id == dpp_id).order_by(DPPComponent.id)
    )
    return result.all()


async def contains(db: AsyncSession, dpp_id: int, other_id: int) -> bool:
    """True if other_id is built into dpp_id, directly or deeper."""
    seen, queue = set(), [dpp_id]
    while queue:
        for _, child in await components_of(db, queue.pop()):
            if child.id == other_id:
                return True
            if child.id not in seen:
                seen.add(child.id)
                queue.append(child.id)
    return False


async def origin_of(db: AsyncSession, dpp_id: int) -> Optional[str]:
    """Where it was produced, as far as its passport says."""
    result = await db.execute(
        select(DPPEvent.location)
        .where(DPPEvent.dpp_id == dpp_id, DPPEvent.event_type == "production", DPPEvent.location.is_not(None))
        .order_by(DPPEvent.occurred_on.desc(), DPPEvent.id.desc())
    )
    return result.scalars().first()


def product_id_of(dpp: DPP) -> str:
    return dpp.product_identifier or dpp.dpp_uuid
