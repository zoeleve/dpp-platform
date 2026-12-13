"""Public access to a published passport through an unguessable link (QR code).

Publishing alone shows a passport to logged-in users. It becomes visible to anyone
only when its owner (or an admin) also creates a public link.
"""
import secrets
from typing import Any

from fastapi import APIRouter, Depends, HTTPException, Request, Response, status
from fastapi.responses import FileResponse
from reportlab.graphics import renderSVG
from reportlab.graphics.barcode.qr import QrCodeWidget
from reportlab.graphics.shapes import Drawing
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.configs.config import settings
from app.db.database_postgre import get_db
from app.models.dpp import DPP
from app.models.dpp_event import DPPEvent
from app.models.dpp_public_link import DPPPublicLink
from app.models.user import User
from app.routers.dpp_file import STATIC_DIR
from app.schemas.dpp_public import PublicComponent, PublicDPP, PublicLink
from app.utils.auth import require_writer
from app.utils.documents import documents_of, file_response
from app.utils.visibility import PUBLIC, contains, filter_data
from app.utils.components import components_of, origin_of
from app.utils.dpp_access import ensure_can_view
from app.utils.history import LIFECYCLE_TYPES, manages
from app.utils.jwt_handler import get_current_active_user

router = APIRouter(prefix="/dpp", tags=["DPP Public"])

# Free-form notes stay behind the login
PUBLIC_EVENTS = [kind for kind in LIFECYCLE_TYPES if kind != "note"]
PUBLIC_FIELDS = ["manufacturer", "model_number", "serial_number", "production_date", "description",
                 "category", "submodels"]


def _page_url(request: Request, token: str) -> str:
    base = settings.PUBLIC_BASE_URL or f"{request.url.scheme}://{request.headers['host']}"
    return f"{base.rstrip('/')}/p/{token}"


def _link(request: Request, link: DPPPublicLink | None, dpp: DPP, user: User) -> PublicLink:
    can_manage = manages(dpp, user)
    if not link:
        return PublicLink(can_manage=can_manage)
    return PublicLink(token=link.token, url=_page_url(request, link.token), can_manage=can_manage)


async def _dpp(dpp_id: int, db: AsyncSession) -> DPP:
    dpp = await db.get(DPP, dpp_id)
    if not dpp:
        raise HTTPException(status_code=404, detail="DPP not found")
    return dpp


async def _managed_dpp(dpp_id: int, db: AsyncSession, user: User) -> DPP:
    dpp = await _dpp(dpp_id, db)
    if not manages(dpp, user):
        raise HTTPException(status_code=403, detail="Only the owner or an admin can manage the public link")
    return dpp


async def _shared_dpp(token: str, db: AsyncSession) -> DPP:
    """The passport behind a public link. Unpublishing closes the link without deleting it."""
    result = await db.execute(
        select(DPP).join(DPPPublicLink, DPPPublicLink.dpp_id == DPP.id).where(DPPPublicLink.token == token)
    )
    dpp = result.scalar_one_or_none()
    if not dpp or not dpp.is_published:
        raise HTTPException(status_code=404, detail="This passport is not available")
    return dpp


# --- Managing the link (login required) ---

@router.get("/json/{dpp_id}/public-link", response_model=PublicLink)
async def get_public_link(
    dpp_id: int,
    request: Request,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_active_user),
):
    dpp = await _dpp(dpp_id, db)
    ensure_can_view(dpp, current_user)
    return _link(request, await db.get(DPPPublicLink, dpp.id), dpp, current_user)


@router.post("/json/{dpp_id}/public-link", response_model=PublicLink)
async def create_public_link(
    dpp_id: int,
    request: Request,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(require_writer),
):
    dpp = await _managed_dpp(dpp_id, db, current_user)
    if not dpp.is_published:
        raise HTTPException(status_code=400, detail="Publish the DPP first")

    link = await db.get(DPPPublicLink, dpp.id)
    if not link:
        link = DPPPublicLink(dpp_id=dpp.id, token=secrets.token_urlsafe(16))
        db.add(link)
        await db.commit()
    return _link(request, link, dpp, current_user)


@router.delete("/json/{dpp_id}/public-link", status_code=status.HTTP_204_NO_CONTENT)
async def delete_public_link(
    dpp_id: int,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(require_writer),
):
    dpp = await _managed_dpp(dpp_id, db, current_user)
    link = await db.get(DPPPublicLink, dpp.id)
    if link:
        await db.delete(link)
        await db.commit()
    return Response(status_code=status.HTTP_204_NO_CONTENT)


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
