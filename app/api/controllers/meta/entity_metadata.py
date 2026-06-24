from app.services.meta.entity_metadata import EntityMetadataServices
from app.api.schema.entity_metadata import EntityInfoRequest
from fastapi import APIRouter, Depends, HTTPException
from app.config.logger import custom_logger

logger = custom_logger()

router = APIRouter()    

@router.post("/entity-info")
async def get_entity_info(
    payload: EntityInfoRequest,
    entity_metadata_services: EntityMetadataServices = Depends(EntityMetadataServices)
):
    """
    Fetch entity info and then store it if data is provided.
    """
    try:
        entity_data = await entity_metadata_services.get_entity_info(
            entity_id=payload.entity_id,
            platform_id=payload.platform_id,
            integrationId=payload.integrationId,
            access_token=payload.access_token,
            active_identities_id=payload.active_identities_id,
        )

        await entity_metadata_services.store_entity_info(
            integrationId=payload.integrationId,
            entity_id=payload.entity_id,
            platform_id=payload.platform_id,
            entity_info=entity_data
        )

        return entity_data

    except HTTPException as e:
        raise e
    except Exception as e:
        logger.error(f"Unexpected error in get_entity_info route: {str(e)}", exc_info=True)
        raise HTTPException(status_code=500, detail="Internal Server Error")
