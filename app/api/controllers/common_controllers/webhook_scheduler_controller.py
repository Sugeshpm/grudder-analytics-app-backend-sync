

from fastapi import APIRouter, Depends, HTTPException
from app.config.logger import custom_logger
from app.cron.cron import CronServices


logger = custom_logger()
router = APIRouter()


@router.get("/initialise", response_model=dict)
async def get ( cron_service: CronServices = Depends()):
    try:
        job_id = await cron_service.init_webhook_scheduler()
        print(job_id)
        return {
            "message": "Trigger sync successful.",
            "job_id": job_id
        }
    except Exception as e:
        error_message = f"An unexpected error occurred: {str(e)}"
        logger.error(f"Error in schedule_integration_sync: {error_message}")
        raise HTTPException(status_code=500, detail=error_message)
    
    
    
    