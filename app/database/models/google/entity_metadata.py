
"""Entity Metadata Model for Google Ads"""

from datetime import datetime
from typing import Optional
from pydantic import BaseModel, Field
from bson import ObjectId
from beanie import Document, PydanticObjectId
from app.config.env import ENTITY_DATA_COLLECTION


class GoogleEntityMetadata(Document):
    integrationId: PydanticObjectId
    organizationId: PydanticObjectId
    platform: PydanticObjectId
    entity: PydanticObjectId
    name: str
    platform_data: Optional[dict] = None
    createdAt: datetime
    updatedAt: datetime
    campaign_id: str

    class Settings:
        name = ENTITY_DATA_COLLECTION 


    class Config:
        json_encoders = {ObjectId: str}


class GoogleCampaignMetadata(Document):
    integrationId: PydanticObjectId
    organizationId: PydanticObjectId
    platform: PydanticObjectId
    entity: PydanticObjectId 
    name: str
    platform_data: Optional[dict] = None
    createdAt: Optional[datetime] = datetime.utcnow()
    updatedAt: Optional[datetime] = datetime.utcnow()    
    campaign_id: Optional[str] = None  
    etag: Optional[str] = None
    
    class Settings:
        name = ENTITY_DATA_COLLECTION


class GoogleAdgroupMetadata(Document):
    integrationId: PydanticObjectId
    organizationId: PydanticObjectId
    platform: PydanticObjectId
    campaignId: Optional[PydanticObjectId] 
    entity: PydanticObjectId 
    name: str
    platform_data: Optional[dict] = None
    createdAt: Optional[datetime] = datetime.utcnow()
    updatedAt: Optional[datetime] = datetime.utcnow()    
    adgroup_id: Optional[str] = None  
    
    class Settings:
        name = ENTITY_DATA_COLLECTION