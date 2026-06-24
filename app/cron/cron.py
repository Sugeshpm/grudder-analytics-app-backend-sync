import asyncio
import json
from datetime import datetime, timezone
from apscheduler.schedulers.asyncio import AsyncIOScheduler
from apscheduler.jobstores.memory import MemoryJobStore
from apscheduler.triggers.cron import CronTrigger
from apscheduler.events import EVENT_JOB_EXECUTED, EVENT_JOB_ERROR, EVENT_JOB_SUBMITTED, JobEvent
from app.config.env import SCHEDULE_HOUR, SCHEDULE_MINUTE

# Logger
from app.config.logger import custom_logger

# Services
from app.pipeline.meta import MetaServices
from app.pipeline.google import GoogleServices
from app.services.common.integration_services import IntegrationServices
from app.services.common.platform import PlatformServices
from app.services.web_socket.socket import  connections, websocket_listener, event_broadcast_websocket

# Initialize Services
integration_services = IntegrationServices()
meta_services = MetaServices()
google_services = GoogleServices()

platform_services = PlatformServices()

# Logger Setup
logger = custom_logger()

# Scheduler Setup
jobstores = {"default": MemoryJobStore()}
scheduler = AsyncIOScheduler(jobstores=jobstores)
job_args_map = {}

# Job Listener
def job_listener(event: JobEvent):
    """Handles job execution events."""
    job_start_time = datetime.now().strftime('%Y-%m-%d %H:%M:%S')
    job_id = event.job_id
    integration_id = job_args_map.get(job_id)

    message = None

    if event.code == EVENT_JOB_SUBMITTED:
        message = json.dumps({
            "integration_id": integration_id, "job_id": job_id, 
            "status": "started", "start_time": job_start_time
        })
    elif event.code == EVENT_JOB_EXECUTED:
        asyncio.create_task(integration_services.update(integration_id,
                                                         {
            "syncStatus": "SUCCESS",
            "lastSyncAt": datetime.now(timezone.utc),
            "updatedAt": datetime.now(timezone.utc)
        }))
        message = json.dumps({
            "integration_id": integration_id, "job_id": job_id, 
            "status": "completed", "end_time": datetime.now().strftime('%Y-%m-%d %H:%M:%S')
        })
    elif event.code == EVENT_JOB_ERROR and hasattr(event, 'exception'):
        message = json.dumps({
            "integration_id": integration_id, "job_id": job_id, 
            "status": "failed", "exception": str(event.exception)
        })

    if message:
        logger.info(f"🕒 Job status: {message}")
        for websocket in list(connections):  
            asyncio.create_task(event_broadcast_websocket(websocket, message))

scheduler.add_listener(job_listener, EVENT_JOB_EXECUTED | EVENT_JOB_ERROR | EVENT_JOB_SUBMITTED)

# CronServices Class
class CronServices:
    def __init__(self):
        self.integration_services = IntegrationServices()
        self.meta_services = MetaServices()
        self.google_services = GoogleServices()
        self.platform_services = PlatformServices()

    async def run_integration_sync(self, integration_id: str) -> str:
        """Schedules a one-time integration sync for a given integration ID."""
        try:
            logger.info(f"Starting integration sync for ID: {integration_id}")

            await self.integration_services.update(integration_id, {"syncStatus": "PENDING"})

            integration_details = await self.integration_services.get_by_id(integration_id)
            if not integration_details:
                logger.error(f"Integration details not found for ID: {integration_id}")
                raise ValueError(f"Integration details not found for ID: {integration_id}")

            platform_id = integration_details.get("platform")
            platform_details = await self.platform_services.get_by_id(platform_id)
            if not platform_details:
                logger.error(f"Platform details not found for platform ID: {platform_id}")
                raise ValueError(f"Platform details not found for platform ID: {platform_id}")

            platform_name = platform_details.get("name", "").lower()
            platform_services_map = {
                "meta": self.meta_services.process_integrations,
                "google": self.google_services.google_process_integrations
            }

            if platform_name not in platform_services_map:
                logger.error(f"Unsupported platform: {platform_name} for integration {integration_id}")
                raise ValueError(f"Unsupported platform: {platform_name}")

            sync_job = scheduler.add_job(
                func=platform_services_map[platform_name],
                args=[integration_id],
            )

            job_args_map[sync_job.id] = integration_id
            logger.info(f"Integration sync scheduled with job ID: {sync_job.id} for integration ID: {integration_id}")

            return sync_job.id

        except Exception as e:
            logger.error(f"Error scheduling integration sync for integration ID {integration_id}: {str(e)}", exc_info=True)
            raise

    async def run_all_integrations_sync(self) -> None:
        """Schedules a one-time sync for all integrations, ensuring one platform finishes before the next starts."""
        try:
            platforms = await self.platform_services.get_all({})

            platform_services_map = {
                "meta": self.meta_services.process_integrations,
                "google": self.google_services.google_process_integrations
            }

            for platform in platforms:
                platform_id = platform["id"]
                platform_name = platform["name"].lower()

                if platform_name in platform_services_map:
                    integrations = await self.integration_services.get_all(
                        {"platform": platform_id, "status": True}
                    )

                    for integration in integrations:
                        integration_id = integration["id"]
                        schedule_time = CronTrigger(hour=SCHEDULE_HOUR, minute=SCHEDULE_MINUTE)
                        sync_job = scheduler.add_job(
                            func=platform_services_map[platform_name],
                            args=[integration_id],
                            trigger=schedule_time
                        )
                        job_args_map[sync_job.id] = integration_id

        except Exception as e:
            logger.error(f"Failed to schedule integrations sync: {e}")

    async def schedule_organization_integrations_sync(self, organization_id, hours, minutes) -> str:
        """Schedules an automatic sync for all integrations under a particular organization."""
        try:
            integrations = await self.integration_services.get_all(
                {"organizationId": organization_id, "status": True}
            )

            USER_SCHEDULE_HOUR = hours
            USER_SCHEDULE_MINUTES = minutes

            job_ids = [] 

            for integration in integrations:
                integration_id = integration["id"]
                schedule_time = CronTrigger(hour=USER_SCHEDULE_HOUR, minute=USER_SCHEDULE_MINUTES)

                sync_job = scheduler.add_job(
                    func=self.meta_services.process_integrations,
                    args=[integration_id],
                    trigger=schedule_time
                )
                job_args_map[sync_job.id] = integration_id
                job_ids.append(sync_job.id)

            return job_ids  

        except Exception as e:
            logger.error(f"Failed to schedule integrations sync: {e}")
            raise Exception(f"Error scheduling sync: {e}")

    async def start_scheduler(self) -> None:
        """Starts the scheduler and schedules all integrations."""
        scheduler.start()
        logger.info(f"⏳ Scheduler Triggred with schedule time: {SCHEDULE_HOUR}:{SCHEDULE_MINUTE}")
        await self.run_all_integrations_sync()

    async def init_webhook_scheduler():
        logger.info("Initiated webhook schedulers")