"""Entity model for the application."""

from typing import List, Optional, Union
from datetime import datetime
from beanie import Document, PydanticObjectId
from pydantic import Field, BaseModel
from bson import ObjectId
from app.config.env import ENTITIES_COLLECTION
from fastapi import Query

class PlatformItem(BaseModel):
    platformId: Optional[PydanticObjectId] = None

class Entity(Document):
    id: Optional[PydanticObjectId] = Field(default=None, alias="_id")
    name: Optional[str] = None
    isActive: Optional[bool] = None
    platforms: Optional[Union[List[PlatformItem], PlatformItem]] = None
    createdAt: Optional[datetime] = None
    updatedAt: Optional[datetime] = None
    level: Optional[str] = None

    class Settings:
        name = ENTITIES_COLLECTION

    class Config:
        json_encoders = {
            PydanticObjectId: str,  
            datetime: lambda v: v.isoformat(),  
        }

class Filter(BaseModel):
    
    name: Optional[str] = Query(None, description="Filter by entity name")
    platformId: Optional[str] = Query(None, description="Filter by platformId")
    isActive: Optional[bool] = Query(None, description="Filter by isActive")
