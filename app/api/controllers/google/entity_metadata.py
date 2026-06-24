"""This module defines the controller for fetching entity metadata from the Google API."""

from app.services.google.entity_metadata import EntityMetadataServices
from fastapi import APIRouter, HTTPException, Depends
from app.config.logger import custom_logger

logger = custom_logger()
router = APIRouter()

@router.get("/entity-metadata")
async def get_entity_metadata(
    integrationId: str,
    entity_id: str,
    platform_id: str,
    access_token: str,
    entity_metadata_services: EntityMetadataServices = Depends(EntityMetadataServices)
):
    """
    Fetch entity metadata from the Google API.
    """
    try:
        results = await entity_metadata_services.get_entity_metadata(
            integrationId=integrationId,
            entity_id=entity_id,
            platform_id=platform_id,
            access_token=access_token,
        )

        await entity_metadata_services.store_entity_metadata(
            integrationId, entity_id, platform_id, results
        )

        return results

    except HTTPException:
        raise 
    except Exception as e:
        logger.error(f"Unexpected error in get_entity_metadata: {str(e)}", exc_info=True)
        raise HTTPException(status_code=500, detail="Internal Server Error")
