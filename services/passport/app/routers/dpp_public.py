"""What anyone can read without logging in: the public part of a published passport,
found by its link (QR code), its product ID, or the list of those that chose to be in it.
"""
from typing import Any

from fastapi import APIRouter, Depends, HTTPException, Query, Request, Response
from fastapi.responses import FileResponse
from reportlab.graphics import renderSVG
from reportlab.graphics.barcode.qr import QrCodeWidget
from reportlab.graphics.shapes import Drawing
from sqlalchemy import func, or_, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.configs.config import settings
from app.configs.roles import Role
from app.db.database_postgre import get_db
from app.models.dpp import DPP
from app.models.dpp_catalog_entry import DPPCatalogEntry
from app.models.dpp_event import DPPEvent
from app.models.dpp_public_link import DPPPublicLink
from app.models.user import User
from app.routers.dpp_file import STATIC_DIR
from app.schemas.dpp_public import (Catalog, CatalogChoice, CatalogItem, PublicComponent, PublicDPP, PublicLink,
                                    PublicMatch, PublicTarget)
from app.utils.auth import require_writer
from app.utils.documents import documents_of, file_response
from app.utils.visibility import PUBLIC, contains, filter_data
from app.utils.components import components_of, origin_of
from app.utils.dpp_access import ensure_can_view
from app.utils.history import LIFECYCLE_TYPES, manages, record
from app.utils.jwt_handler import get_current_active_user

router = APIRouter(prefix="/dpp", tags=["DPP Public"])

# Free-form notes stay behind the login
PUBLIC_EVENTS = [kind for kind in LIFECYCLE_TYPES if kind != "note"]
PUBLIC_FIELDS = ["manufacturer", "model_number", "serial_number", "production_date", "description",
                 "category", "submodels"]


def _page_url(request: Request, token: str) -> str:
    base = settings.PUBLIC_BASE_URL or f"{request.url.scheme}://{request.headers['host']}"
    return f"{base.rstrip('/')}/p/{token}"


async def _dpp(dpp_id: int, db: AsyncSession) -> DPP:
    dpp = await db.get(DPP, dpp_id)
    if not dpp:
        raise HTTPException(status_code=404, detail="DPP not found")
    return dpp


async def _shared_dpp(token: str, db: AsyncSession) -> DPP:
    """The passport behind a public link. Unpublishing closes the link."""
    result = await db.execute(
        select(DPP).join(DPPPublicLink, DPPPublicLink.dpp_id == DPP.id).where(DPPPublicLink.token == token)
    )
    dpp = result.scalar_one_or_none()
    if not dpp or not dpp.is_published:
        raise HTTPException(status_code=404, detail="This passport is not available")
    return dpp


# --- For logged-in users ---

async def _link_of(dpp: DPP, user: User, request: Request, db: AsyncSession) -> PublicLink:
    link = await db.get(DPPPublicLink, dpp.id) if dpp.is_published else None
    can_manage = user.role != Role.VIEWER and manages(dpp, user)
    listed = await db.get(DPPCatalogEntry, dpp.id) is not None
    if not link:
        return PublicLink(listed=listed, can_manage=can_manage)
    return PublicLink(token=link.token, url=_page_url(request, link.token), listed=listed, can_manage=can_manage)


@router.get("/json/{dpp_id}/public-link", response_model=PublicLink)
async def get_public_link(
    dpp_id: int,
    request: Request,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_active_user),
):
    dpp = await _dpp(dpp_id, db)
    ensure_can_view(dpp, current_user)
    return await _link_of(dpp, current_user, request, db)


@router.put("/json/{dpp_id}/catalog", response_model=PublicLink)
async def set_catalog_listing(
    dpp_id: int,
    choice: CatalogChoice,
    request: Request,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(require_writer),
):
    """Puts the passport in the public list, or takes it out. It shows there while published."""
    dpp = await _dpp(dpp_id, db)
    if not manages(dpp, current_user):
        raise HTTPException(status_code=403, detail="Only the owner or an admin can change the listing")
    entry = await db.get(DPPCatalogEntry, dpp.id)
    if choice.listed != (entry is not None):
        if choice.listed:
            db.add(DPPCatalogEntry(dpp_id=dpp.id))
        else:
            await db.delete(entry)
        record(db, dpp, current_user, "updated",
               changes=[{"field": "catalog", "old": not choice.listed, "new": choice.listed}])
        await db.commit()
    return await _link_of(dpp, current_user, request, db)


# --- The public list (no login) ---

@router.get("/public-catalog", response_model=Catalog)
async def read_catalog(
    q: str = Query("", max_length=100),
    limit: int = Query(24, ge=1, le=50),
    offset: int = Query(0, ge=0),
    db: AsyncSession = Depends(get_db),
):
    """Only passports whose owner chose to be listed. Searches what the list itself shows."""
    query = (select(DPP, DPPPublicLink.token)
             .join(DPPCatalogEntry, DPPCatalogEntry.dpp_id == DPP.id)
             .join(DPPPublicLink, DPPPublicLink.dpp_id == DPP.id)
             .where(DPP.is_published == True))  # noqa: E712
    if q.strip():
        text = q.strip().replace("\\", "\\\\").replace("%", "\\%").replace("_", "\\_")
        columns = (DPP.title, DPP.dpp_uuid, DPP.dpp_data["manufacturer"].as_string())
        query = query.where(or_(*[column.ilike(f"%{text}%", escape="\\") for column in columns]))
    total = (await db.execute(select(func.count()).select_from(query.subquery()))).scalar_one()
    rows = (await db.execute(query.order_by(DPP.title, DPP.id).limit(limit).offset(offset))).all()
    return Catalog(total=total, items=[CatalogItem(
        token=token, title=dpp.title, product_id=dpp.product_identifier or dpp.dpp_uuid,
        manufacturer=(dpp.dpp_data or {}).get("manufacturer"),
        category=(dpp.dpp_data or {}).get("category"),
    ) for dpp, token in rows])


# --- For logged-in users who come from the public page ---

@router.get("/public/{token}/passport", response_model=PublicTarget)
async def open_public_passport(
    token: str,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_active_user),
):
    """Where a reader of the public page goes after logging in."""
    return PublicTarget(id=(await _shared_dpp(token, db)).id)


@router.get("/public-lookup", response_model=PublicMatch)
async def find_by_product_id(
    product_id: str = Query(..., min_length=3, max_length=200),
    db: AsyncSession = Depends(get_db),
):
    """Exact match only: there is no public list to browse."""
    result = await db.execute(
        select(DPPPublicLink.token)
        .join(DPP, DPP.id == DPPPublicLink.dpp_id)
        .where(DPP.is_published == True,  # noqa: E712
               or_(DPP.dpp_uuid == product_id, DPP.product_identifier == product_id))
        .limit(1))
    token = result.scalar_one_or_none()
    if not token:
        raise HTTPException(status_code=404, detail="This passport is not available")
    return PublicMatch(token=token)


# --- Reading through the link (no login) ---

def _public_paths(value: Any, private: str, public: str) -> Any:
    """Points imported files at the public route instead of the one that needs a token."""
    if isinstance(value, dict):
        return {key: _public_paths(item, private, public) for key, item in value.items()}
    if isinstance(value, list):
        return [_public_paths(item, private, public) for item in value]
    if isinstance(value, str) and value.startswith(private):
        return public + value[len(private):]
    return value


def _shown_data(dpp: DPP) -> dict:
    data, _ = filter_data(dpp.dpp_data, PUBLIC)
    shown = {field: data[field] for field in PUBLIC_FIELDS if data.get(field) is not None}
    if "description" not in shown and isinstance(data.get("attributes"), dict):
        shown["description"] = data["attributes"].get("description")
    return shown


async def _public_components(db: AsyncSession, dpp: DPP) -> list:
    shown = []
    for link, child in await components_of(db, dpp.id):
        public = await db.get(DPPPublicLink, child.id) if child.is_published else None
        if not public:
            shown.append(PublicComponent(role=link.role))
            continue
        shown.append(PublicComponent(
            role=link.role,
            title=child.title,
            manufacturer=(child.dpp_data or {}).get("manufacturer"),
            origin=await origin_of(db, child.id),
            token=public.token,
        ))
    return shown


@router.get("/public/{token}", response_model=PublicDPP)
async def read_public_dpp(token: str, db: AsyncSession = Depends(get_db)):
    dpp = await _shared_dpp(token, db)
    events = (await db.execute(
        select(DPPEvent)
        .where(DPPEvent.dpp_id == dpp.id, DPPEvent.event_type.in_(PUBLIC_EVENTS))
        .order_by(DPPEvent.occurred_on.desc(), DPPEvent.recorded_at.desc(), DPPEvent.id.desc())
    )).scalars().all()
    data = _public_paths(_shown_data(dpp), f"/dpp/files/static/{dpp.dpp_uuid}/", f"/dpp/public/{token}/files/")

    return PublicDPP(
        title=dpp.title,
        product_id=dpp.product_identifier or dpp.dpp_uuid,
        events=events,
        components=await _public_components(db, dpp),
        documents=await documents_of(db, dpp.id, PUBLIC),
        hidden_sections=filter_data(dpp.dpp_data, PUBLIC)[1],
        **data,
    )


@router.get("/public/{token}/qr.svg")
async def public_qr_code(token: str, request: Request, db: AsyncSession = Depends(get_db)):
    await _shared_dpp(token, db)
    widget = QrCodeWidget(_page_url(request, token))
    left, bottom, right, top = widget.getBounds()
    size = 300
    drawing = Drawing(size, size, transform=[size / (right - left), 0, 0, size / (top - bottom), 0, 0])
    drawing.add(widget)
    return Response(content=renderSVG.drawToString(drawing), media_type="image/svg+xml")


@router.get("/public/{token}/files/{file_path:path}")
async def read_public_file(token: str, file_path: str, db: AsyncSession = Depends(get_db)):
    """Only files the public page shows: the folder also holds the original AAS source."""
    dpp = await _shared_dpp(token, db)
    if not contains(_shown_data(dpp), f"/dpp/files/static/{dpp.dpp_uuid}/{file_path}"):
        raise HTTPException(status_code=404, detail="File not found")

    static_root = STATIC_DIR.resolve()
    folder = (static_root / dpp.dpp_uuid).resolve()
    location = (folder / file_path).resolve()
    if folder.parent != static_root or not location.is_relative_to(folder) or not location.is_file():
        raise HTTPException(status_code=404, detail="File not found")
    return FileResponse(location)


@router.get("/public/{token}/documents/{document_id}")
async def read_public_document(token: str, document_id: int, db: AsyncSession = Depends(get_db)):
    dpp = await _shared_dpp(token, db)
    return await file_response(db, dpp.id, document_id, PUBLIC)
