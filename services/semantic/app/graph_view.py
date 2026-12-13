"""Turns a passport's RDF into the nodes and edges the UI draws."""
from urllib.parse import unquote

from rdflib import RDF, Graph, Literal

# The rdf:type values that become a kind of node
KINDS = {"AssetAdministrationShell": "passport", "Submodel": "submodel", "Organization": "organization"}
# Predicates whose value names their subject, so they are not drawn as a node of their own
NAMING = ("title", "name")


def _tail(uri) -> str:
    return unquote(str(uri).rstrip("/").split("/")[-1].split("#")[-1])


def build_view(turtle: str) -> dict:
    graph = Graph()
    graph.parse(data=turtle, format="turtle")

    nodes = {}

    def node(uri) -> str:
        key = str(uri)
        if key not in nodes:
            nodes[key] = {"id": key, "label": _tail(uri), "kind": "reference", "value": key}
        return key

    for subject in set(graph.subjects()):
        nodes[node(subject)]["kind"] = "resource"
    for subject, kind in graph.subject_objects(RDF.type):
        nodes[node(subject)]["kind"] = KINDS.get(_tail(kind), "resource")
    for subject, predicate, value in graph:
        if _tail(predicate) in NAMING and isinstance(value, Literal):
            key = node(subject)
            nodes[key]["label"] = nodes[key]["value"] = str(value)

    edges = []
    for subject, predicate, obj in graph:
        label = _tail(predicate)
        if predicate == RDF.type or (label in NAMING and isinstance(obj, Literal)):
            continue
        if isinstance(obj, Literal):
            if not str(obj):
                continue  # an empty element has nothing to show
            # One node per property: equal values of different properties stay apart
            target = f"{subject}|{predicate}|{obj}"
            nodes[target] = {"id": target, "label": str(obj), "kind": "value", "value": str(obj)}
        else:
            target = node(obj)
        edges.append({"source": node(subject), "target": target, "label": label})

    return {"nodes": list(nodes.values()), "edges": edges}
