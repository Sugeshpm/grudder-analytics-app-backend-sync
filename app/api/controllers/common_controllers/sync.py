

from fastapi import APIRouter, HTTPException, Depends
from app.config.logger import custom_logger
from app.cron.cron import CronServices

# Initialize Logger
logger = custom_logger()

# Initialize FastAPI Router
router = APIRouter()

# Initialize Cron Service
cron_service = CronServices()

@router.get("/schedule", response_model=dict)
async def schedule_integration_sync(integration_id: str, cron_service: CronServices = Depends()):
    """
    API endpoint to schedule an integration sync for a specific integration.
    """
    try:
        job_id = await cron_service.run_integration_sync(integration_id)
        print(job_id)
        return {
            "message": "Trigger sync successful.",
            "job_id": job_id
        }
    except Exception as e:
        error_message = f"An unexpected error occurred: {str(e)}"
        logger.error(f"Error in schedule_integration_sync: {error_message}")
        raise HTTPException(status_code=500, detail=error_message)

@router.get("/organization-schedule", response_model=dict)
async def organization_integration_sync(organization_id: str, hours: int, minutes: int, cron_service: CronServices = Depends()):
    """
    API endpoint to schedule an integration sync for all integrations under a specific organization.
    """
    try:
        job_ids = await cron_service.schedule_organization_integrations_sync(organization_id, hours, minutes)
        return {
            "message": "Trigger sync successful.",
            "job_ids": job_ids  
        }
    except Exception as e:
        error_message = f"An unexpected error occurred: {str(e)}"
        logger.error(f"Error in organization_integration_sync: {error_message}")
        raise HTTPException(status_code=500, detail=error_message)
