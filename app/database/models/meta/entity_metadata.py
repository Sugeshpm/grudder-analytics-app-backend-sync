"""This module contains the EntityMetadata, CampaignMetadata, AdsetMetadata, AdMetadata models."""

from typing import Optional
from datetime import datetime
from beanie import Document, PydanticObjectId
from pydantic import Field
from app.config.env import  ENTITY_DATA_COLLECTION


class EntityMetadata(Document):
    id: PydanticObjectId = Field(alias="_id")
    integrationId: PydanticObjectId
    organizationId: PydanticObjectId
    platform: PydanticObjectId
    entity: PydanticObjectId 
    name: str
    platform_data: Optional[dict] = None
    createdAt: Optional[datetime] = datetime.utcnow()
    updatedAt: Optional[datetime] = datetime.utcnow()    
    campaign_id: Optional[str] = None  
    adset_id: Optional[str] = None     
    ad_id: Optional[str] = None        
    campaignId: Optional[PydanticObjectId] = None  
    adsetId: Optional[PydanticObjectId] = None   
      

    class Settings:
        name = ENTITY_DATA_COLLECTION 

class CampaignMetadata(Document):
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

class AdsetMetadata(Document):
    integrationId: PydanticObjectId
    organizationId: PydanticObjectId
    platform: PydanticObjectId
    entity: PydanticObjectId 
    name: str
    platform_data: Optional[dict] = None
    createdAt: Optional[datetime] = datetime.utcnow()
    updatedAt: Optional[datetime] = datetime.utcnow()   
    adset_id: Optional[str] = None     
    campaignId: Optional[PydanticObjectId] = None  
    etag: Optional[str] = None
    
    class Settings:
        name = ENTITY_DATA_COLLECTION 

class AdMetadata(Document):
    integrationId: PydanticObjectId
    organizationId: PydanticObjectId
    platform: PydanticObjectId
    entity: PydanticObjectId 
    name: str
    platform_data: Optional[dict] = None
    createdAt: Optional[datetime] = datetime.utcnow()
    updatedAt: Optional[datetime] = datetime.utcnow()    
    ad_id: Optional[str] = None        
    campaignId: Optional[PydanticObjectId] = None  
    adsetId: Optional[PydanticObjectId] = None  
    etag: Optional[str] = None   
    
    class Settings:
        name = ENTITY_DATA_COLLECTION 


