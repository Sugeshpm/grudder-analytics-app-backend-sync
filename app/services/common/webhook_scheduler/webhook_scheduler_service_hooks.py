import datetime
import os
from app.config.logger import custom_logger
from app.database.enums.webhook_scheduler_enums import ReportType
from app.database.models.common.webhook_scheduler import WebhookScheduler
logger = custom_logger()
ENV = os.getenv("ENV", "development")


class WebhookSchedulerServiceHooks:
    def __init__(self):
        pass

    async def post_create_webhook_scheduler(self, webhook_scheduler: WebhookScheduler):
        pass
    
    async def init_webhook_scheduler(self):
        # if ENV == "development":
        #     logger.info("Skipping webhook scheduler initialization in development environment")
        #     return
        logger.info("Initializing webhook scheduler")
        webhook_schedulers = await WebhookScheduler.find().to_list(None)
        logger.info(f"Found {len(webhook_schedulers)} webhook schedulers to initialize")
        
    async def execute_webhook_scheduler(self, webhook_scheduler: WebhookScheduler):
        is_valid = self.validate_webhook_scheduler(webhook_scheduler)
        if is_valid:
           match webhook_scheduler.reportType:
               case ReportType.META_COMBINATION_REPORT:
                   return await self.process_meta_combination_report(webhook_scheduler)
               case _:
                   raise ValueError(f"Unsupported report type: {webhook_scheduler.reportType}")
    
    def validate_webhook_scheduler(self, webhook_scheduler: WebhookScheduler):
        if not webhook_scheduler.reportFilters.get("organizationId"):
            raise ValueError("Organization ID is required")
        
    async def process_meta_combination_report(self, webhook_scheduler: WebhookScheduler):
        organization_id = webhook_scheduler.reportFilters.get("organizationId")
        connections = webhook_scheduler.reportFilters.get("connections")
        #I need yesterday start date and end date with morning 12:00:00 AM and evening 11:59:59 PM
        yesterdayStartDate = datetime.now() - datetime.timedelta(days=1).replace(hour=0, minute=0, second=0, microsecond=0)
        yesterdayEndDate = datetime.now() - datetime.timedelta(days=1).replace(hour=23, minute=59, second=59, microsecond=999999)
        level = "AD"
        
        
        pipeline = await self.base_pipeline.base_pipeline( level, organization_id, connections, yesterdayStartDate, yesterdayEndDate, "platform_id" )
        
        
        pass