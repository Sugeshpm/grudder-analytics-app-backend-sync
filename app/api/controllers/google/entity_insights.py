from fastapi import APIRouter, HTTPException, Depends
from app.services.google.entity_insights import EntityInsightsServices
from app.api.schema.entity_insights import GoogleEntityInsightsRequest
from app.config.logger import custom_logger

logger = custom_logger()
router = APIRouter()

@router.post("/entity-insights")
async def get_entity_insights(
    payload: GoogleEntityInsightsRequest, 
    entity_insights_services: EntityInsightsServices = Depends(EntityInsightsServices) 
):
    """
    Fetch entity insights based on the provided parameters.
    """
    try:
        insights_data = await entity_insights_services.get_entity_insights(
            integrationId=payload.integrationId,
            entity_id=payload.entity_id,
            platform_id=payload.platform_id,
            onboarded_date=payload.onboarded_date,
            start_date=payload.start_date,
            end_date=payload.end_date,
            current_date=payload.current_date,
            access_token=payload.access_token,
            last_sync_date=payload.last_sync_date,
        )

        await entity_insights_services.store_entity_insights(
            payload.integrationId, payload.entity_id, payload.platform_id, insights_data
        )

        return {"data": insights_data}
    except Exception as e:
        logger.error(f"Error fetching entity insights: {e}")
        raise HTTPException(status_code=500, detail="Internal Server Error")
