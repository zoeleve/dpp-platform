"""The drawing built from a passport's RDF."""
import sys

import pytest

from app.graph_view import build_view
from app.snapshot import to_turtle

TURTLE = """
@prefix dpp: <http://dpp-platform.org/dpp/> .
@prefix aas: <https://admin-shell.io/aas/3/0/> .
@prefix dcterms: <http://purl.org/dc/terms/> .

dpp:p1 a aas:AssetAdministrationShell ;
    dcterms:title "Pump" ;
    aas:submodel <http://dpp-platform.org/dpp/p1/Carbon> .

<http://dpp-platform.org/dpp/p1/Carbon> a aas:Submodel ;
    dcterms:title "Carbon footprint" ;
    aas:semanticId <urn:example:carbon> ;
    dpp:production "10" ;
    dpp:transport "10" .
"""


def view():
    result = build_view(TURTLE)
    return result["nodes"], result["edges"]


def test_nodes_are_named_and_typed():
    nodes, _ = view()
    named = {(n["label"], n["kind"]) for n in nodes}
    assert ("Pump", "passport") in named
    assert ("Carbon footprint", "submodel") in named
    assert ("urn:example:carbon", "reference") in named


def test_types_and_names_are_not_drawn_and_equal_values_stay_apart():
    nodes, edges = view()
    assert sorted(e["label"] for e in edges) == ["production", "semanticId", "submodel", "transport"]
    assert [n["label"] for n in nodes if n["kind"] == "value"] == ["10", "10"]
    ids = {n["id"] for n in nodes}
    assert all(e["source"] in ids and e["target"] in ids for e in edges)


@pytest.mark.skipif(getattr(sys.modules.get("app.rdf_converter"), "STAND_IN", False),
                    reason="needs the proprietary RDF converter")
def test_element_names_with_spaces_do_not_break_the_graph():
    result = build_view(to_turtle({
        "dpp_uuid": "p1", "title": "Pump", "is_published": False, "created_at": None,
        "dpp_data": {"submodels": [{
            "idShort": "Carbon footprint", "semanticId": "urn:example:a b",
            "submodelElements": {"CO2 kg": "120", "Βάρος": "3"},
        }]},
    }))
    assert {"CO2 kg", "Βάρος"} <= {edge["label"] for edge in result["edges"]}
