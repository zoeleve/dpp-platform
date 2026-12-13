"""Withheld submodels never become RDF."""
from app.visibility import PRIVATE, PROFESSIONAL, PUBLIC, filter_snapshot

DPP = {"dpp_data": {"submodels": [
    {"idShort": "Open"},
    {"idShort": "Trade", "visibility": "professional"},
    {"idShort": "Secret", "visibility": "private"},
    {"idShort": "Odd", "visibility": "friends"},
]}}


def names(level):
    return [sm["idShort"] for sm in filter_snapshot(DPP, level)["dpp_data"]["submodels"]]


def test_levels():
    assert names(PUBLIC) == ["Open"]
    assert names(PROFESSIONAL) == ["Open", "Trade"]
    assert names(PRIVATE) == ["Open", "Trade", "Secret", "Odd"]
    assert len(DPP["dpp_data"]["submodels"]) == 4
