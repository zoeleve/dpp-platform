"""Who sees which parts of a passport.

Every submodel and document is public, for professionals, or private to whoever manages
the passport. Publishing decides whether others see the passport at all; this decides how much.
"""
from typing import Any, Optional, Tuple

from sqlalchemy import case, func, literal_column

from app.configs.roles import Role
from app.models.dpp import DPP
from app.models.user import User
from app.utils.history import manages

PUBLIC, PROFESSIONAL, PRIVATE = 0, 1, 2
RANKS = {"public": PUBLIC, "professional": PROFESSIONAL, "private": PRIVATE}

# Sub-roles that work on products. An admin assigns them
PROFESSIONAL_SUBROLES = {"manufacturer", "technician", "distributor", "recycler",
                         "inspector", "auditor", "partner"}


def user_level(user: User) -> int:
    return PROFESSIONAL if user.subrole in PROFESSIONAL_SUBROLES else PUBLIC


def level_for(dpp: DPP, user: User) -> int:
    return PRIVATE if manages(dpp, user) else user_level(user)


def can_see(visibility: Optional[str], level: int) -> bool:
    # A value nobody knows is treated as private
    return RANKS.get(visibility or "public", PRIVATE) <= level


def filter_data(data: Optional[dict], level: int) -> Tuple[dict, int]:
    """The data a reader at this level gets, and how many submodels were withheld."""
    data = dict(data or {})
    submodels = data.get("submodels") or []
    shown = [sm for sm in submodels if not isinstance(sm, dict) or can_see(sm.get("visibility"), level)]
    if "submodels" in data:
        data["submodels"] = shown
    return data, len(submodels) - len(shown)


def contains(value: Any, text: str) -> bool:
    if isinstance(value, dict):
        return any(contains(item, text) for item in value.values())
    if isinstance(value, list):
        return any(contains(item, text) for item in value)
    return value == text


def searchable_data(user: User):
    """The dpp_data column as this user may search it (PostgreSQL), so that
    a hit never reveals what a withheld submodel says."""
    if user.role == Role.ADMIN:
        return DPP.dpp_data
    allowed = [name for name, rank in RANKS.items() if rank <= user_level(user)]
    condition = " || ".join(["!exists(@.visibility)"] + [f'@.visibility == "{name}"' for name in allowed])
    submodels = func.jsonb_path_query_array(
        func.coalesce(DPP.dpp_data["submodels"], literal_column("'[]'::jsonb")),
        literal_column(f"'$[*] ? ({condition})'::jsonpath"),
    )
    reduced = func.jsonb_set(DPP.dpp_data, literal_column("'{submodels}'::text[]"), submodels)
    return case((DPP.owner_id == user.id, DPP.dpp_data), else_=reduced)
