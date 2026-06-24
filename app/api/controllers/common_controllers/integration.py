
from app.database.models.common.integration import Filter
from fastapi import APIRouter, Depends, HTTPException
from app.config.logger import custom_logger
from app.services.common.integration_services import IntegrationServices

logger = custom_logger()
router = APIRouter()


@router.get("/integrations")
async def get_all_integrations(
    filters: Filter = Depends(Filter), 
    integration_services: IntegrationServices = Depends(IntegrationServices)
):
    """
    Fetch all integrations based on filters.
    """
    try:
        integrations = await integration_services.get_all(filters)
        return integrations

    except HTTPException as e:
        raise e
    except Exception as e:
        logger.error(f"Unexpected error in get_all_integrations route: {str(e)}", exc_info=True)
        raise HTTPException(status_code=500, detail="Internal Server Error")