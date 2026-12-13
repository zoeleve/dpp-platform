import re
from datetime import datetime
from types import SimpleNamespace

from app.rdf_converter import convert_dpp_to_rdf

# Characters an IRI cannot contain. Anything else, Greek included, stays as typed
_NOT_IN_IRI = re.compile(r'[\x00-\x20<>"{}|^`\\]')


def _iri_safe(text: str) -> str:
    return _NOT_IN_IRI.sub(lambda match: f"%{ord(match.group()):02X}", text)


def _safe_submodel(submodel):
    """Element names and semantic ids become IRIs, and "CO2 kg" would break the whole graph."""
    if not isinstance(submodel, dict):
        return submodel
    safe = dict(submodel)
    if isinstance(safe.get("submodelElements"), dict):
        safe["submodelElements"] = {_iri_safe(key): value for key, value in safe["submodelElements"].items()}
    if isinstance(safe.get("semanticId"), str):
        safe["semanticId"] = _iri_safe(safe["semanticId"])
    return safe


def to_turtle(dpp: dict) -> str:
    created = dpp.get("created_at")
    data = dpp.get("dpp_data")
    if isinstance(data, dict) and isinstance(data.get("submodels"), list):
        data = {**data, "submodels": [_safe_submodel(sm) for sm in data["submodels"]]}
    return convert_dpp_to_rdf(SimpleNamespace(
        **{**dpp, "dpp_data": data, "created_at": datetime.fromisoformat(created) if created else None}
    ))
