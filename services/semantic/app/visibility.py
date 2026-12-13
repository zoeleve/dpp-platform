"""Leaves out of a passport what a reader may not see, before it becomes RDF."""

PUBLIC, PROFESSIONAL, PRIVATE = 0, 1, 2
RANKS = {"public": PUBLIC, "professional": PROFESSIONAL, "private": PRIVATE}
PROFESSIONAL_SUBROLES = {"manufacturer", "technician", "distributor", "recycler",
                         "inspector", "auditor", "partner"}


def filter_snapshot(dpp: dict, level: int) -> dict:
    data = dpp.get("dpp_data")
    if not isinstance(data, dict) or not isinstance(data.get("submodels"), list):
        return dpp
    shown = [sm for sm in data["submodels"]
             if not isinstance(sm, dict) or RANKS.get(sm.get("visibility") or "public", PRIVATE) <= level]
    return {**dpp, "dpp_data": {**data, "submodels": shown}}
