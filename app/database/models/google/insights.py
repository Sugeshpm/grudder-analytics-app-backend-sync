"""This module contains the model for Google Entity Insights."""

from typing import Optional
from datetime import datetime
from beanie import Document, PydanticObjectId
from app.config.env import INSIGHTS_DATA_COLLECTION

class GoogleEntityInsights(Document):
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



