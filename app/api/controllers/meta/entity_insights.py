from app.services.meta.entity_insights import EntityInsightServices
from app.api.schema.entity_insights import EntityInsightsRequest
from fastapi import APIRouter, Depends, HTTPException
from app.config.logger import custom_logger

logger = custom_logger()

router = APIRouter()


@router.post("/entity-insights")
async def get_entity_insights(
    payload: EntityInsightsRequest,
    entity_insight_services: EntityInsightServices = Depends(EntityInsightServices)
):
    """
    Fetch entity insights and then store it if data is provided.
    """
    try:
        entity_data = await entity_insight_services.get_entity_insights(
            entity_id=payload.entity_id,
            platform_id=payload.platform_id,
            integrationId=payload.integrationId,
            access_token=payload.access_token,
            active_identities_id=payload.active_identities_id,
            onboarded_date=payload.onboarded_date,
            current_date=payload.current_date,
            start_date=payload.start_date,
            end_date=payload.end_date,
            last_sync_date=payload.last_sync_date,
        )

        # Store the entity insights in the database
        await entity_insight_services.store_entity_insights(
            integrationId=payload.integrationId,
            entity_id=payload.entity_id,
            platform_id=payload.platform_id,
            insights_data=entity_data
        )

        return entity_data

    except HTTPException as e:
        raise e
    except Exception as e:
        logger.error(f"Unexpected error in get_entity_insights route: {str(e)}", exc_info=True)
        raise HTTPException(status_code=500, detail="Internal Server Error")