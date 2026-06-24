"""This module contains the EntityInsightsData model."""


from typing import Optional
from datetime import datetime
from beanie import Document, PydanticObjectId
from app.config.env import INSIGHTS_DATA_COLLECTION

class EntityInsights(Document):
    integrationId: PydanticObjectId
    organizationId: PydanticObjectId
    platform: PydanticObjectId
    entity: PydanticObjectId 
    identifierId: PydanticObjectId 
    createdAt: datetime
    updatedAt: datetime    
    insights: Optional[dict] = None

    class Settings:
        name = INSIGHTS_DATA_COLLECTION



