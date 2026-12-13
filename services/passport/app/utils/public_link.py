"""Every published passport has a public link: the token its QR code carries.

The token is made once and kept. Unpublishing closes the link, publishing again
reopens the same one, so codes already printed keep working.
"""
import secrets

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.dpp import DPP
from app.models.dpp_public_link import DPPPublicLink


def _new_link(dpp_id: int) -> DPPPublicLink:
    return DPPPublicLink(dpp_id=dpp_id, token=secrets.token_urlsafe(16))


async def ensure_public_link(db: AsyncSession, dpp: DPP) -> None:
    """Adds the link if there is none. The caller commits."""
    if not await db.get(DPPPublicLink, dpp.id):
        db.add(_new_link(dpp.id))


async def link_published_passports(db: AsyncSession) -> int:
    """For passports published before publishing alone made them public."""
    result = await db.execute(
        select(DPP.id)
        .outerjoin(DPPPublicLink, DPPPublicLink.dpp_id == DPP.id)
        .where(DPP.is_published == True, DPPPublicLink.dpp_id == None))  # noqa: E711, E712
    missing = result.scalars().all()
    for dpp_id in missing:
        db.add(_new_link(dpp_id))
    await db.commit()
    return len(missing)
