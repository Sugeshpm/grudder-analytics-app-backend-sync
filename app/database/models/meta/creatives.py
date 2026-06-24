"""This module contains the model for the creatives collection."""

from typing import List, Optional, Dict
from datetime import datetime
from beanie import Document, PydanticObjectId
from app.config.env import CREATIVE_COLLECTION

class Creative(Document):
    creative_id: str  
    name: str  
    status: str  
    object_type: str  
    title: str 
    adId: Optional[List[PydanticObjectId]] = None
    video_id: Optional[str] = None 
    image_hash: Optional[str] = None 
    asset_feed_spec: Optional[Dict] = None
    object_story_spec: Optional[Dict] = None
    integrationId: PydanticObjectId  
    platform: PydanticObjectId  
    createdAt: datetime  
    updatedAt: datetime  

    class Settings:
        name = CREATIVE_COLLECTION
