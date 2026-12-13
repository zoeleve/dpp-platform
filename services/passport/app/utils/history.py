"""Writing history entries and deciding who may record which."""
from typing import Any, Dict, List

from app.configs.roles import Role
from app.models.dpp import DPP
from app.models.dpp_event import DPPEvent
from app.models.user import User

LIFECYCLE_TYPES = ["production", "transport", "repair", "recycling", "inspection", "note"]

# What a user may record on a published passport of someone else
SUBROLE_EVENTS = {
    "manufacturer": ["production"],
    "distributor": ["transport"],
    "technician": ["repair"],
    "recycler": ["recycling"],
    "inspector": ["inspection"],
    "auditor": ["inspection"],
}


def manages(dpp: DPP, user: User) -> bool:
    return user.role == Role.ADMIN or dpp.owner_id == user.id


def allowed_event_types(dpp: DPP, user: User) -> List[str]:
    if user.role == Role.VIEWER:
        return []
    if manages(dpp, user):
        return LIFECYCLE_TYPES
    if dpp.is_published:
        return SUBROLE_EVENTS.get(user.subrole, [])
    return []


def record(db, dpp: DPP, user: User, event_type: str, **fields) -> DPPEvent:
    """Adds an entry to the session; the caller commits it together with the change."""
    event = DPPEvent(
        dpp_id=dpp.id,
        event_type=event_type,
        actor_id=user.id,
        actor_name=user.username,
        actor_subrole=user.subrole,
        **fields,
    )
    db.add(event)
    return event


def _flatten(value: Any, path: str, out: Dict[str, Any]) -> None:
    if path == "submodels" and isinstance(value, list):
        for index, submodel in enumerate(value):
            if not isinstance(submodel, dict):
                continue
            name = f"submodels.{submodel.get('idShort') or index}"
            _flatten(submodel.get("semanticId"), f"{name}.semanticId", out)
            if submodel.get("visibility") not in (None, "public"):
                out[f"{name}.visibility"] = submodel["visibility"]
            _flatten(submodel.get("submodelElements"), name, out)
    elif isinstance(value, dict):
        for key, item in value.items():
            _flatten(item, f"{path}.{key}" if path else str(key), out)
    elif value not in (None, "", []):
        out[path] = value


def snapshot(dpp: DPP) -> Dict[str, Any]:
    """The editable content of a passport as {path: value}."""
    out: Dict[str, Any] = {}
    _flatten({**(dpp.dpp_data or {}), "title": dpp.title, "product_id": dpp.dpp_uuid}, "", out)
    return out


def changes_between(before: Dict[str, Any], after: Dict[str, Any]) -> List[dict]:
    return [
        {"field": field, "old": before.get(field), "new": after.get(field)}
        for field in sorted(before.keys() | after.keys())
        if before.get(field) != after.get(field)
    ]
