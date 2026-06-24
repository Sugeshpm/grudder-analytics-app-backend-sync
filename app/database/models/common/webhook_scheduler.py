from datetime import datetime
from typing import Optional
from app.config.env import WEBHOOK_SCHEDULER_COLLECTION

from app.database.enums.webhook_scheduler_enums import ReportType
from beanie import Document, PydanticObjectId
from pydantic import Field

class WebhookScheduler(Document):
    id: PydanticObjectId = Field(default_factory=PydanticObjectId, alias="_id")
    name: str
    description: Optional[str] = None
    targetUrl: str
    cronExpression: str
    reportType: ReportType
    reportFilters: Optional[dict] = None
    isActive: bool
    createdAt: Optional[datetime] = datetime.now()
    updatedAt: Optional[datetime] = datetime.now()

    class Settings:
        name = WEBHOOK_SCHEDULER_COLLECTION
        
        
        