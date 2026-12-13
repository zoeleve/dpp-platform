# semantic service

RDF graphs and SPARQL queries for DPPs.

| Method | Path | Description |
|---|---|---|
| `POST` | `/dpp/sparql/query` | SPARQL SELECT against Fuseki |
| `GET` | `/dpp/sparql/graph/{id}` | Graph of one DPP (nodes and edges) |

- Never reads the passport database. It builds its own copy in Redis from `dpp.events`.
- Only published DPPs are in Fuseki. Drafts can be viewed as a graph, not queried.
- Verifies tokens with the public key only. A deactivated user keeps access until the token expires.
- `app/rdf_converter.py` is proprietary and ignored by git.

Tests: `docker compose exec semantic pytest`
