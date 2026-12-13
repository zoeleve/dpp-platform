"""Searching must not reveal withheld submodels. Needs the real engine and PostgreSQL."""
import sys
from uuid import uuid4

import pytest
from sqlalchemy import delete

from app.configs.roles import Role
from app.db.database_postgre import AsyncSessionLocal
from app.models.dpp import DPP
from app.models.user import User
from app.schemas.dpp import SearchSchema
from app.utils import dpp_search_engine

if getattr(sys.modules["app.utils.dpp_search_engine"], "STAND_IN", False):
    pytest.skip("needs the proprietary search engine", allow_module_level=True)

# Ids no real account has
OWNER = User(id=2_000_000_001, username="owner", role=Role.USER)
PRO = User(id=2_000_000_002, username="pro", role=Role.USER, subrole="recycler")
PLAIN = User(id=2_000_000_003, username="plain", role=Role.USER)


async def test_withheld_submodels_never_match(running_database):
    marker = uuid4().hex
    words = {level: f"{level}{marker}" for level in ("public", "professional", "private")}
    dpp = DPP(title="visibility test", dpp_uuid=marker, owner_id=OWNER.id, is_published=True, dpp_data={
        "submodels": [{"idShort": level, "visibility": level, "submodelElements": {"v": word}}
                      for level, word in words.items()]})

    async with AsyncSessionLocal() as db:
        db.add(dpp)
        await db.commit()
        try:
            async def found(user, **search):
                _, total = await dpp_search_engine.search_dpps(db, SearchSchema(**search), user)
                return total == 1

            for user, readable in [(OWNER, {"public", "professional", "private"}),
                                   (PRO, {"public", "professional"}), (PLAIN, {"public"})]:
                for level, word in words.items():
                    simple = await found(user, search_mode="simple", keywords=word)
                    advanced = await found(user, search_mode="advanced", advanced_criteria=[
                        {"field_key": "submodels", "field_value": word, "match_type": "partial"}])
                    assert (simple, advanced) == (level in readable,) * 2, (user.username, level)
        finally:
            await db.rollback()  # after a failed query the delete would fail too
            await db.execute(delete(DPP).where(DPP.dpp_uuid == marker))
            await db.commit()
