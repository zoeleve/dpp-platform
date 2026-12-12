# semantic service

Not split out yet. The code still lives in `services/passport`.

Will own: the RDF data in Fuseki.
Routes: `/dpp/sparql`.

Moves here: `app/routers/dpp_sparql.py`, `app/schemas/dpp_sparql.py`,
`app/utils/rdf_converter.py`, `app/utils/sparql_client.py`.

Gets DPP changes from passport through events; it must not read the passport database.
