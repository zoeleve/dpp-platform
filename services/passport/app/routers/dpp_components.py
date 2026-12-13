"""The parts of a product that have passports of their own."""
from fastapi import APIRouter, Depends, HTTPException, Response, status
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.configs.roles import Role
from app.db.database_postgre import get_db
from app.models.dpp import DPP
from app.models.dpp_component import DPPComponent
from app.models.user import User
from app.schemas.dpp_component import ComponentCreate, Components, LinkedPassport
from app.utils.auth import require_writer
from app.utils.components import components_of, contains, origin_of, parents_of, product_id_of
from app.utils.dpp_access import ensure_can_view
from app.utils.history import manages, record
from app.utils.jwt_handler import get_current_active_user

router = APIRouter(prefix="/dpp/json", tags=["DPP Components"])


def _can_view(dpp: DPP, user: User) -> bool:
    return user.role == Role.ADMIN or dpp.is_published or dpp.owner_id == user.id


async def _dpp(dpp_id: int, db: AsyncSession, user: User) -> DPP:
    dpp = await db.get(DPP, dpp_id)
    if not dpp:
        raise HTTPException(status_code=404, detail="DPP not found")
    ensure_can_view(dpp, user)
    return dpp


async def _describe(db: AsyncSession, link: DPPComponent, other: DPP) -> LinkedPassport:
    return LinkedPassport(
        link_id=link.id,
        role=link.role,
        dpp_id=other.id,
        title=other.title,
        product_id=product_id_of(other),
        manufacturer=(other.dpp_data or {}).get("manufacturer"),
        origin=await origin_of(db, other.id),
    )


@router.get("/{dpp_id}/components", response_model=Components)
async def get_components(
    dpp_id: int,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_active_user),
):
    dpp = await _dpp(dpp_id, db, current_user)

    components = [
        await _describe(db, link, child) if _can_view(child, current_user)
        else LinkedPassport(link_id=link.id, role=link.role)
        for link, child in await components_of(db, dpp.id)
    ]
    # Passports the reader may not see are left out entirely here
    used_in = [
        await _describe(db, link, parent)
        for link, parent in await parents_of(db, dpp.id) if _can_view(parent, current_user)
    ]
    can_manage = current_user.role != Role.VIEWER and manages(dpp, current_user)
    return Components(components=components, used_in=used_in, can_manage=can_manage)


@router.post("/{dpp_id}/components", response_model=LinkedPassport, status_code=status.HTTP_201_CREATED)
async def add_component(
    dpp_id: int,
    component: ComponentCreate,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(require_writer),
):
    dpp = await _dpp(dpp_id, db, current_user)
    if not manages(dpp, current_user):
        raise HTTPException(status_code=403, detail="Only the owner or an admin can change the components")

    child = await _dpp(component.child_id, db, current_user)
    if child.id == dpp.id or await contains(db, child.id, dpp.id):
        raise HTTPException(status_code=400, detail="A product cannot be a part of itself")

    existing = await db.execute(select(DPPComponent).where(
        DPPComponent.parent_id == dpp.id, DPPComponent.child_id == child.id))
    if existing.scalar_one_or_none():
        raise HTTPException(status_code=400, detail="This component is already added")

    link = DPPComponent(parent_id=dpp.id, child_id=child.id, role=component.role)
    db.add(link)
    record(db, dpp, current_user, "updated",
           changes=[{"field": f"components.{link.role}", "old": None, "new": child.title}])
    await db.commit()
    await db.refresh(link)
    return await _describe(db, link, child)


@router.delete("/{dpp_id}/components/{link_id}", status_code=status.HTTP_204_NO_CONTENT)
async def remove_component(
    dpp_id: int,
    link_id: int,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(require_writer),
):
    dpp = await _dpp(dpp_id, db, current_user)
    if not manages(dpp, current_user):
        raise HTTPException(status_code=403, detail="Only the owner or an admin can change the components")

    link = await db.get(DPPComponent, link_id)
    if not link or link.parent_id != dpp.id:
        raise HTTPException(status_code=404, detail="Component not found")
    child = await db.get(DPP, link.child_id)
    record(db, dpp, current_user, "updated",
           changes=[{"field": f"components.{link.role}", "old": child.title if child else None, "new": None}])
    await db.delete(link)
    await db.commit()
    return Response(status_code=status.HTTP_204_NO_CONTENT)
