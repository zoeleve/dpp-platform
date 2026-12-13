"""Everything that talks to Apache Jena Fuseki."""
import json
import urllib.parse

import httpx

from app.config import settings

# Use the same stable URI as in rdf_converter.py
RDF_BASE_URI = "http://dpp-platform.org"


class SPARQLException(Exception):
    """Custom exception for SPARQL query/update failures."""


def _server() -> str:
    return f"http://{settings.FUSEKI_HOST}:{settings.FUSEKI_PORT}"


def _dataset() -> str:
    return f"{_server()}/{settings.FUSEKI_DATASET_NAME}"


def _client() -> httpx.AsyncClient:
    return httpx.AsyncClient(timeout=15.0, auth=(settings.FUSEKI_USER, settings.FUSEKI_PASSWORD))


def graph_uri(dpp_uuid: str) -> str:
    return f"{RDF_BASE_URI}/dpp/{urllib.parse.quote(dpp_uuid)}"


async def _send(method: str, url: str, ok=(), **kwargs) -> httpx.Response:
    try:
        async with _client() as client:
            response = await client.request(method, url, **kwargs)
    except httpx.RequestError as e:
        raise SPARQLException(f"Could not connect to Fuseki at {url}: {e}")
    if response.is_error and response.status_code not in ok:
        raise SPARQLException(f"Fuseki HTTP Error: {response.status_code} - {response.text}")
    return response


async def ensure_dataset() -> None:
    # 409 means it already exists
    await _send("POST", f"{_server()}/$/datasets", ok=(409,),
                data={"dbName": settings.FUSEKI_DATASET_NAME, "dbType": "tdb2"})


async def put_graph(dpp_uuid: str, turtle: str) -> None:
    await _send("PUT", f"{_dataset()}/data", params={"graph": graph_uri(dpp_uuid)},
                content=turtle.encode("utf-8"), headers={"Content-Type": "text/turtle; charset=utf-8"})


async def delete_graph(dpp_uuid: str) -> None:
    await _send("DELETE", f"{_dataset()}/data", ok=(404,), params={"graph": graph_uri(dpp_uuid)})


async def query(sparql_query: str) -> list:
    """Runs a SELECT and returns one dict per row."""
    response = await _send("GET", f"{_dataset()}/sparql", params={"query": sparql_query},
                           headers={"Accept": "application/sparql-results+json"})
    try:
        bindings = response.json().get("results", {}).get("bindings", [])
    except json.JSONDecodeError:
        raise SPARQLException("Invalid JSON response from Fuseki.")
    return [{k: v["value"] for k, v in row.items()} for row in bindings]
