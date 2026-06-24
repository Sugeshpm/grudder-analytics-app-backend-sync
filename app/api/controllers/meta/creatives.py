
from app.services.meta.creatives import CreativeServices
from fastapi import APIRouter, Depends, HTTPException
from app.config.logger import custom_logger
from app.api.schema.creative import CreativeRequest

logger = custom_logger()

router = APIRouter()

@router.post("/creatives")
async def get_creatives(
    payload: CreativeRequest,
    creative_services: CreativeServices = Depends(CreativeServices)
):
    """
    Fetch creative data from the API and store it in the database.
    """
    try:
        creative_data = await creative_services.get_creative_data(
            integrationId=payload.integrationId,
            access_token=payload.access_token,
            active_identities_id=payload.active_identities_id
        )

        await creative_services.store_creative_data(
            integrationId=payload.integrationId,
            platform_id=payload.platform_id,
            creative_data=creative_data
        )

        return creative_data

    except HTTPException as e:
        raise e
    except Exception as e:
        logger.error(f"Unexpected error in get_creatives route: {str(e)}", exc_info=True)
        raise HTTPException(status_code=500, detail="Internal Server Error")