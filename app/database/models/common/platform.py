"""Platform model for getting platform information."""

from datetime import datetime
from beanie import Document
from fastapi import Query
from pydantic import BaseModel, Field
from typing import Optional
from bson import ObjectId
from app.config.env import PLATFORM_COLLECTION

class Platform(Document):
    """Platform model for Platform information."""

    name: str 
    isActive: Optional[bool] = None    
    createdAt: Optional[datetime] = None 
    updatedAt: Optional[datetime] = None 

    class Settings:
        name = PLATFORM_COLLECTION

class Filter(BaseModel):
    """Filter model for querying jobs."""

    isActive: Optional[str] = Query(None, description="Filter by integration ID")
    name: Optional[str] = Query(None, description="Filter by entity name")
    