from datetime import datetime
from types import SimpleNamespace

from app.rdf_converter import convert_dpp_to_rdf


def to_turtle(dpp: dict) -> str:
    created = dpp.get("created_at")
    return convert_dpp_to_rdf(SimpleNamespace(
        **{**dpp, "created_at": datetime.fromisoformat(created) if created else None}
    ))
