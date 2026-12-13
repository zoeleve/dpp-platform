"""Storing attached files and reading them back."""
import shutil
from pathlib import Path

from fastapi import HTTPException
from fastapi.responses import FileResponse
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.dpp_document import DPPDocument
from app.utils.visibility import can_see

DOCUMENT_DIR = Path("uploads/documents")
MAX_SIZE = 10 * 1024 * 1024

# extension -> (content type, the bytes such a file starts with)
ALLOWED = {
    ".pdf": ("application/pdf", b"%PDF-"),
    ".png": ("image/png", b"\x89PNG\r\n\x1a\n"),
    ".jpg": ("image/jpeg", b"\xff\xd8\xff"),
    ".jpeg": ("image/jpeg", b"\xff\xd8\xff"),
}


def folder(dpp_id: int) -> Path:
    return DOCUMENT_DIR / str(dpp_id)


def remove_folder(dpp_id: int) -> None:
    shutil.rmtree(folder(dpp_id), ignore_errors=True)


async def documents_of(db: AsyncSession, dpp_id: int, level: int) -> list:
    result = await db.execute(
        select(DPPDocument).where(DPPDocument.dpp_id == dpp_id).order_by(DPPDocument.id))
    return [doc for doc in result.scalars().all() if can_see(doc.visibility, level)]


async def file_response(db: AsyncSession, dpp_id: int, document_id: int, level: int) -> FileResponse:
    doc = await db.get(DPPDocument, document_id)
    # A withheld document looks the same as one that does not exist
    if not doc or doc.dpp_id != dpp_id or not can_see(doc.visibility, level):
        raise HTTPException(status_code=404, detail="Document not found")
    path = folder(dpp_id) / doc.stored_name
    if not path.is_file():
        raise HTTPException(status_code=404, detail="Document not found")
    return FileResponse(path, media_type=doc.content_type, filename=doc.filename,
                        headers={"X-Content-Type-Options": "nosniff"})
