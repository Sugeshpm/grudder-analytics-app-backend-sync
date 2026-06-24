

"""This module contains the EntityField model for the metadata fields collection."""

from datetime import datetime
from typing import List
from beanie import Document, PydanticObjectId
from pydantic import Field, BaseModel
from app.config.env import INSIGHTFIELDS_COLLECTION
from typing import Optional
from fastapi import Query

class InsightField(Document):
    Field: str
    datatype: Optional[str] = None
    category: Optional[str] = None
    isActive: Optional[bool] = None 

    class Settings:
        name = INSIGHTFIELDS_COLLECTION

    class Config:
        json_encoders = {
            PydanticObjectId: str,  
            datetime: lambda v: v.isoformat(),  
        }

class Filter(BaseModel):
    entity: Optional[str] = Query(None, description="Filter by entity")
    platform: Optional[str] = Query(None, description="Filter by platform")
    
    
