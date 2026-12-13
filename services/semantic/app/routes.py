from fastapi import APIRouter, HTTPException, Depends, status
from app.auth import CurrentUser, get_current_user
from app import fuseki
from app.fuseki import SPARQLException, RDF_BASE_URI
from app.schemas import SPARQLQueryRequest, SPARQLQueryResponse
from app.snapshot import to_turtle
from app.store import Store, get_store
from loguru import logger
from rdflib import Graph
import rdflib.term
import re
from urllib.parse import unquote

router = APIRouter(prefix="/dpp/sparql", tags=["DPP SPARQL"])


@router.post("/query", response_model=SPARQLQueryResponse)
async def sparql_query_execution(
        request: SPARQLQueryRequest,
        store: Store = Depends(get_store),
        current_user: CurrentUser = Depends(get_current_user)
):
    """
    Executes a raw SPARQL SELECT query against the semantic store (Fuseki).
    Only SELECT queries are permitted.
    
    SECURITY:
    - Admins can query everything.
    - Regular users can ONLY query graphs that are PUBLISHED.
    - Queries MUST specify target graphs explicitly (via URIs in the query).
    """

    # 1. Basic Query Validation (Allow PREFIXes)
    # Remove PREFIX lines to check for SELECT
    clean_query = re.sub(r"(?i)PREFIX\s+[\w-]+:\s*<[^>]+>", "", request.query).strip()
    
    if not clean_query.upper().startswith("SELECT"):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Only SPARQL SELECT queries are allowed for this endpoint."
        )

    # 2. Access Control Logic
    if not current_user.is_admin:
        # Strip comments and string literals before authorization check to prevent
        # bypass via embedding a valid UUID inside a comment or string literal
        clean_for_auth = re.sub(r'#[^\n]*', '', request.query)
        clean_for_auth = re.sub(r'"[^"]*"', '""', clean_for_auth)
        clean_for_auth = re.sub(r"'[^']*'", "''", clean_for_auth)

        base_uri_pattern = re.escape(RDF_BASE_URI + "/dpp/")
        matches = re.findall(f"{base_uri_pattern}([^\\s>}}]+)", clean_for_auth)
        
        if not matches:
            # Block queries that don't target specific graphs (to protect default graph)
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Non-admin users must specify target Graphs explicitly in the query."
            )

        for uuid_part in matches:
            # Extract UUID (remove sub-paths like /Submodel)
            dpp_uuid = uuid_part.split("/")[0]
            
            dpp = await store.get_by_uuid(dpp_uuid)
            
            if not dpp:
                raise HTTPException(
                    status_code=status.HTTP_403_FORBIDDEN,
                    detail=f"Access denied to unknown graph: {dpp_uuid}"
                )
            
            # STRICT CHECK: Must be Published
            if not dpp["is_published"]:
                # Optional: Allow owner to see their own drafts?
                # For now, we implement "Only Publish" as requested.
                # If you want to allow owners, uncomment:
                # if dpp.owner_id != current_user.id:
                raise HTTPException(
                    status_code=status.HTTP_403_FORBIDDEN,
                    detail=f"Access denied to unpublished graph: {dpp_uuid}"
                )

    # 3. Execution via the client
    try:
        raw_results = await fuseki.query(request.query)

        # Return the raw results from Fuseki
        return SPARQLQueryResponse(
            total_count=len(raw_results),
            limit=request.limit,
            offset=request.offset,
            results=raw_results,
        )

    except SPARQLException as e:
        logger.error(f"SPARQL Execution Error: {e}")
        # Handling connection/execution errors from Fuseki
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"SPARQL Query Execution Failed: {str(e)}"
        )
    except Exception as e:
        logger.exception("Unexpected error in SPARQL endpoint")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"An unexpected error occurred during SPARQL execution: {str(e)}"
        )

@router.get("/graph/{dpp_id}")
async def get_dpp_graph_visualization(
    dpp_id: int,
    store: Store = Depends(get_store),
    current_user: CurrentUser = Depends(get_current_user)
):
    """
    Returns the RDF graph for a specific DPP in a format suitable for visualization
    (Nodes and Edges JSON).
    """
    # 1. Get the DPP from the local copy
    dpp = await store.get(dpp_id)
    if not dpp:
        raise HTTPException(status_code=404, detail="DPP not found")
    
    # Access Control: Admin can see everything, others check ownership/published status
    if not current_user.is_admin:
        if not dpp["is_published"] and dpp["owner_id"] != current_user.id:
            raise HTTPException(status_code=403, detail="Not authorized to view this unpublished DPP")

    try:
        # 3. Generate RDF on-the-fly, so drafts render without being in Fuseki
        rdf_data = to_turtle(dpp)

        # 4. Parse RDF using rdflib
        g = Graph()
        g.parse(data=rdf_data, format="turtle")

        # 5. Convert to Nodes/Edges format
        nodes = []
        edges = []
        added_nodes = set()

        for s, p, o in g:
            # Add Subject Node
            s_str = str(s)
            if s_str not in added_nodes:
                label = unquote(s_str.split("/")[-1])
                nodes.append({
                    "id": s_str,
                    "label": label, # Simple label from URI (decoded)
                    "type": "Resource"
                })
                added_nodes.add(s_str)

            # Add Object Node (if it's a URI, not a Literal)
            # If it's a Literal, we can treat it as a property of the subject,
            # or a separate node depending on visualization preference.
            # For graph viz, usually Literals are leaf nodes.
            o_str = str(o)
            if o_str not in added_nodes:
                is_literal = isinstance(o, rdflib.term.Literal)
                label = o_str if len(o_str) < 30 else o_str[:30] + "..."
                nodes.append({
                    "id": o_str,
                    "label": unquote(label) if not is_literal else label, # Decode if URI
                    "type": "Literal" if is_literal else "Resource"
                })
                added_nodes.add(o_str)

            # Add Edge
            edges.append({
                "source": s_str,
                "target": o_str,
                "label": str(p).split("/")[-1].split("#")[-1] # Extract predicate name
            })

        return {"nodes": nodes, "edges": edges}

    except Exception as e:
        logger.error(f"Failed to generate graph visualization: {e}")
        raise HTTPException(status_code=500, detail=f"Failed to generate graph: {str(e)}")
