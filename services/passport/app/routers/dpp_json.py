# app/routers/dpp_json.py
from fastapi import APIRouter, HTTPException, Depends, status
from sqlalchemy.orm import Session
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func, or_, and_
from app.db.database_postgre import get_db
from app.models.dpp import DPP
from app.models.user import User
from app.configs.roles import Role
from app.schemas.dpp import (
    DPPCreate,
    DPPUpdate,
    DPPResponse,
    DPPStatus,
    DPPStats,
    SearchSchema,
    SearchResponse,
    SearchMode
)
from app.utils.auth import require_writer
from app.utils.history import changes_between, record, snapshot
from app.utils.jwt_handler import get_current_active_user
from app.utils.dpp_access import ensure_can_view
from app.utils.documents import remove_folder
from app.utils.public_link import ensure_public_link
from app.utils.visibility import PRIVATE, can_see, filter_data, level_for
from app.routers.dpp_file import has_static_folder
from app.utils.dpp_search_engine import search_dpps
from app.events.publisher import publish_dpp_upserted, publish_dpp_deleted
from loguru import logger

router = APIRouter(prefix="/dpp/json", tags=["DPP JSON"])

def to_dpp_response(dpp: DPP, current_user: User) -> DPPResponse:
    """
    Converts SQLAlchemy DPP model to Pydantic DPPResponse and calculates is_owner.
    """
    response = DPPResponse.model_validate(dpp)
    response.is_owner = (dpp.owner_id == current_user.id)
    level = level_for(dpp, current_user)
    if level < PRIVATE:
        # Both copies of the submodels: the parsed one and the raw column
        response.submodels = [sm for sm in response.submodels if can_see(sm.visibility, level)]
        response.dpp_data, response.hidden_sections = filter_data(response.dpp_data, level)
    return response

@router.get("/stats", response_model=DPPStats)
async def get_dpp_stats(
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_active_user)
):
    """
    Returns global statistics for DPPs:
    - Total count
    - Published count
    - Draft count
    - My DPPs count (owned by current user)
    """
    # Total DPPs
    total_query = select(func.count()).select_from(DPP)
    total_count = (await db.execute(total_query)).scalar_one()

    # Published DPPs
    published_query = select(func.count()).select_from(DPP).where(DPP.is_published == True)
    published_count = (await db.execute(published_query)).scalar_one()

    # Draft DPPs
    draft_query = select(func.count()).select_from(DPP).where(DPP.is_published == False)
    draft_count = (await db.execute(draft_query)).scalar_one()

    # My DPPs
    my_dpps_query = select(func.count()).select_from(DPP).where(DPP.owner_id == current_user.id)
    my_dpps_count = (await db.execute(my_dpps_query)).scalar_one()

    return DPPStats(
        total_dpps=total_count,
        published_dpps=published_count,
        draft_dpps=draft_count,
        my_dpps=my_dpps_count
    )

@router.post("/", response_model=DPPResponse)
async def create_dpp(
    dpp: DPPCreate, 
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(require_writer)
):
    dpp_dict = dpp.dict()
    
    # Extract specific columns
    title = dpp_dict.pop("title")
    dpp_uuid = dpp_dict.pop("product_id")

    # Check if DPP with the same UUID already exists
    existing_dpp = await db.execute(select(DPP).where(DPP.dpp_uuid == dpp_uuid))
    if existing_dpp.scalar_one_or_none():
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"A DPP with Product ID '{dpp_uuid}' already exists."
        )

    # A leftover file folder (deleted DPP) must not be claimable by a new DPP
    if has_static_folder(dpp_uuid):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Product ID '{dpp_uuid}' is reserved."
        )
    
    # The rest of the data goes into the JSONB column
    new_dpp = DPP(
        title=title,
        dpp_uuid=dpp_uuid,
        owner_id=current_user.id,
        dpp_data=dpp_dict,  # Store remaining fields (identification, etc.) here
        is_published=False
    )
    
    db.add(new_dpp)
    await db.flush()  # assigns the id the history entry points to
    record(db, new_dpp, current_user, "created")
    await db.commit()
    await db.refresh(new_dpp)

    await publish_dpp_upserted(new_dpp)

    return to_dpp_response(new_dpp, current_user)


@router.get("/{dpp_id}", response_model=DPPResponse)
async def get_dpp(
    dpp_id: int, 
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_active_user)
):
    dpp = await db.get(DPP, dpp_id)
    if not dpp:
        raise HTTPException(status_code=404, detail="DPP not found")

    ensure_can_view(dpp, current_user)

    return to_dpp_response(dpp, current_user)


@router.put("/{dpp_id}", response_model=DPPResponse)
async def update_dpp(
    dpp_id: int, 
    update_data: DPPUpdate, 
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(require_writer)
):
    dpp = await db.get(DPP, dpp_id)
    if not dpp:
        raise HTTPException(status_code=404, detail="DPP not found")

    # Ownership Check: Only owner or Admin can edit
    if current_user.role != Role.ADMIN and dpp.owner_id != current_user.id:
        raise HTTPException(status_code=403, detail="Not authorized to edit this DPP")

    update_dict = update_data.dict(exclude_unset=True)
    before = snapshot(dpp)

    # Handle specific column updates
    if "title" in update_dict:
        dpp.title = update_dict.pop("title")
    if "product_id" in update_dict:
        new_uuid = update_dict.pop("product_id")
        # Check if the new UUID already exists (and it's not the current DPP)
        if new_uuid != dpp.dpp_uuid:
            # File access is resolved by dpp_uuid == folder name, so both must stay in step
            if has_static_folder(dpp.dpp_uuid):
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail="The Product ID of a DPP with imported files cannot be changed."
                )
            if has_static_folder(new_uuid):
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail=f"Product ID '{new_uuid}' is reserved."
                )
            existing_dpp = await db.execute(select(DPP).where(DPP.dpp_uuid == new_uuid))
            if existing_dpp.scalar_one_or_none():
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail=f"A DPP with Product ID '{new_uuid}' already exists."
                )
        dpp.dpp_uuid = new_uuid

    # A client that does not mention visibility must not make anything public by accident
    previous = {sm.get("idShort"): sm.get("visibility") for sm in (dpp.dpp_data or {}).get("submodels") or []
                if isinstance(sm, dict)}
    for sm in update_dict.get("submodels") or []:
        if "visibility" not in sm:
            sm["visibility"] = previous.get(sm.get("idShort")) or "public"

    # Merge remaining fields into dpp_data
    if update_dict:
        current_data = dict(dpp.dpp_data) if dpp.dpp_data else {}
        current_data.update(update_dict)
        dpp.dpp_data = current_data

    changes = changes_between(before, snapshot(dpp))
    if changes:
        record(db, dpp, current_user, "updated", changes=changes)

    await db.commit()
    await db.refresh(dpp)

    await publish_dpp_upserted(dpp)

    return to_dpp_response(dpp, current_user)


@router.put("/{dpp_id}/publish", response_model=DPPStatus)
async def publish_dpp(
        dpp_id: int,
        db: AsyncSession = Depends(get_db),
        current_user: User = Depends(require_writer)
):
    """
    Publishes a DPP: its public part is then readable by anyone with its QR code or
    product ID, and logged-in users can find it in search.
    Only the DPP owner or Admin can perform this action.
    """
    dpp = await db.get(DPP, dpp_id)
    if not dpp:
        raise HTTPException(status_code=404, detail="DPP not found")
    
    if current_user.role != Role.ADMIN and dpp.owner_id != current_user.id:
        raise HTTPException(status_code=403, detail="Not authorized to publish this DPP")

    if dpp.is_published:
        return DPPStatus(
            dpp_uuid=dpp.dpp_uuid,
            is_published=True,
            message="DPP is already published. Status not changed."
        )

    dpp.is_published = True
    db.add(dpp)
    await ensure_public_link(db, dpp)
    record(db, dpp, current_user, "published")
    await db.commit()
    await db.refresh(dpp)

    await publish_dpp_upserted(dpp)

    return DPPStatus(
        dpp_uuid=dpp.dpp_uuid,
        is_published=True,
        message="DPP successfully published."
    )


@router.put("/{dpp_id}/unpublish", response_model=DPPStatus)
async def unpublish_dpp(
        dpp_id: int,
        db: AsyncSession = Depends(get_db),
        current_user: User = Depends(require_writer)
):
    """
    Unpublishes a DPP, hiding it from non-owner search results.
    Only the DPP owner or Admin can perform this action.
    """
    dpp = await db.get(DPP, dpp_id)
    if not dpp:
        raise HTTPException(status_code=404, detail="DPP not found")
    
    if current_user.role != Role.ADMIN and dpp.owner_id != current_user.id:
        raise HTTPException(status_code=403, detail="Not authorized to unpublish this DPP")

    if not dpp.is_published:
        return DPPStatus(
            dpp_uuid=dpp.dpp_uuid,
            is_published=False,
            message="DPP is already unpublished. Status not changed."
        )

    dpp.is_published = False
    db.add(dpp)
    record(db, dpp, current_user, "unpublished")
    await db.commit()
    await db.refresh(dpp)

    await publish_dpp_upserted(dpp)

    return DPPStatus(
        dpp_uuid=dpp.dpp_uuid,
        is_published=False,
        message="DPP successfully unpublished."
    )


@router.delete("/{dpp_id}")
async def delete_dpp(
    dpp_id: int, 
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(require_writer)
):
    dpp = await db.get(DPP, dpp_id)
    if not dpp:
        raise HTTPException(status_code=404, detail="DPP not found")
    
    # Ownership Check: Only owner or Admin can delete
    if current_user.role != Role.ADMIN and dpp.owner_id != current_user.id:
        raise HTTPException(status_code=403, detail="Not authorized to delete this DPP")

    await db.delete(dpp)
    await db.commit()
    remove_folder(dpp_id)
    await publish_dpp_deleted(dpp_id)
    return {"detail": f"DPP {dpp_id} deleted successfully"}


@router.post("/search", response_model=SearchResponse)
async def search_dpp_entries(
        search_data: SearchSchema,
        db: AsyncSession = Depends(get_db),
        current_user: User = Depends(get_current_active_user)
):
    """
    Performs search across DPP entries supporting Simple, Advanced, and SPARQL modes.
    Access control (is_published vs. owner_id) is applied automatically.
    """

    if search_data.search_mode == SearchMode.SPARQL:
        # --- SPARQL Search Mode ---
        # NOTE: This part requires the Semantic Web setup (Jena Fuseki connection)
        try:
            # Placeholder for SPARQL client implementation
            return SearchResponse(
                total_count=0,
                limit=search_data.limit,
                offset=search_data.offset,
                results=[],
            )
        except Exception as e:
            logger.exception("SPARQL Query Execution Failed")
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail=f"SPARQL Query Execution Failed: {str(e)}"
            )

    else:
        # --- Simple or Advanced Search Mode (PostgreSQL/JSONB) ---
        try:
            dpps, total_count = await search_dpps(db, search_data, current_user)

            # Map DPP SQLAlchemy objects to DPPResponse Pydantic schemas
            # Use to_dpp_response helper to calculate is_owner
            response_results = [to_dpp_response(dpp, current_user) for dpp in dpps]

            return SearchResponse(
                total_count=total_count,
                limit=search_data.limit,
                offset=search_data.offset,
                results=response_results
            )

        except ValueError as e:
            logger.warning(f"Search failed with ValueError: {e}")
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=str(e)
            )
        except Exception as e:
            logger.exception("An unexpected error occurred during database search.")
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail="An unexpected error occurred during database search."
            )
