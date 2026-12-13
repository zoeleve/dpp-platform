"""Documents attached to a passport."""
from pathlib import Path
from uuid import uuid4

from fastapi import APIRouter, Depends, File, Form, HTTPException, Response, UploadFile, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.configs.roles import Role
from app.db.database_postgre import get_db
from app.models.dpp import DPP
from app.models.dpp_document import DPPDocument
from app.models.user import User
from app.schemas.dpp_document import DocumentKind, DocumentResponse, Documents, Visibility
from app.utils import documents as storage
from app.utils.auth import require_writer
from app.utils.dpp_access import ensure_can_view
from app.utils.history import manages, record
from app.utils.jwt_handler import get_current_active_user
from app.utils.visibility import level_for

router = APIRouter(prefix="/dpp/json", tags=["DPP Documents"])


async def _dpp(dpp_id: int, db: AsyncSession, user: User) -> DPP:
    dpp = await db.get(DPP, dpp_id)
    if not dpp:
        raise HTTPException(status_code=404, detail="DPP not found")
    ensure_can_view(dpp, user)
    return dpp


async def _managed_dpp(dpp_id: int, db: AsyncSession, user: User) -> DPP:
    dpp = await _dpp(dpp_id, db, user)
    if not manages(dpp, user):
        raise HTTPException(status_code=403, detail="Only the owner or an admin can change the documents")
    return dpp


@router.get("/{dpp_id}/documents", response_model=Documents)
async def list_documents(
    dpp_id: int,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_active_user),
):
    dpp = await _dpp(dpp_id, db, current_user)
    return Documents(
        documents=await storage.documents_of(db, dpp.id, level_for(dpp, current_user)),
        can_manage=current_user.role != Role.VIEWER and manages(dpp, current_user),
    )


@router.post("/{dpp_id}/documents", response_model=DocumentResponse, status_code=status.HTTP_201_CREATED)
async def add_document(
    dpp_id: int,
    file: UploadFile = File(...),
    title: str = Form(..., min_length=1, max_length=200),
    kind: DocumentKind = Form(...),
    visibility: Visibility = Form("public"),
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(require_writer),
):
    dpp = await _managed_dpp(dpp_id, db, current_user)

    filename = Path(file.filename or "").name
    extension = Path(filename).suffix.lower()
    if extension not in storage.ALLOWED:
        raise HTTPException(status_code=400, detail="Only PDF, PNG and JPEG files are accepted")
    content = await file.read(storage.MAX_SIZE + 1)
    if len(content) > storage.MAX_SIZE:
        raise HTTPException(status_code=413, detail="The file is larger than 10 MB")
    content_type, signature = storage.ALLOWED[extension]
    if not content.startswith(signature):
        raise HTTPException(status_code=400, detail="The file is not what its name says")

    doc = DPPDocument(
        dpp_id=dpp.id, kind=kind, title=title, visibility=visibility, filename=filename,
        stored_name=f"{uuid4().hex}{extension}", content_type=content_type, size=len(content),
    )
    # Written before the commit: a failed write leaves nothing in the database
    storage.folder(dpp.id).mkdir(parents=True, exist_ok=True)
    (storage.folder(dpp.id) / doc.stored_name).write_bytes(content)

    db.add(doc)
    record(db, dpp, current_user, "updated",
           changes=[{"field": f"documents.{kind}", "old": None, "new": title}])
    await db.commit()
    await db.refresh(doc)
    return doc


@router.delete("/{dpp_id}/documents/{document_id}", status_code=status.HTTP_204_NO_CONTENT)
async def remove_document(
    dpp_id: int,
    document_id: int,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(require_writer),
):
    dpp = await _managed_dpp(dpp_id, db, current_user)
    doc = await db.get(DPPDocument, document_id)
    if not doc or doc.dpp_id != dpp.id:
        raise HTTPException(status_code=404, detail="Document not found")

    path = storage.folder(dpp.id) / doc.stored_name
    record(db, dpp, current_user, "updated",
           changes=[{"field": f"documents.{doc.kind}", "old": doc.title, "new": None}])
    await db.delete(doc)
    await db.commit()
    path.unlink(missing_ok=True)
    return Response(status_code=status.HTTP_204_NO_CONTENT)


@router.get("/{dpp_id}/documents/{document_id}/file")
async def read_document(
    dpp_id: int,
    document_id: int,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_active_user),
):
    dpp = await _dpp(dpp_id, db, current_user)
    return await storage.file_response(db, dpp.id, document_id, level_for(dpp, current_user))
