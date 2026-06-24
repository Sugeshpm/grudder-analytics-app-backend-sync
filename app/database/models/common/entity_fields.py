"""This module contains the EntityField model for the metadata fields collection."""

from datetime import datetime
from typing import List
from beanie import Document, PydanticObjectId
from pydantic import Field, BaseModel
from app.config.env import METADATAFIELDS_COLLECTION
from typing import Optional
from fastapi import Query

class EntityField(Document):
    id: PydanticObjectId = Field(alias="_id")
    platform: PydanticObjectId
    createdAt: datetime
    updatedAt: datetime
    entity: PydanticObjectId
    fields: List[dict]
    table: Optional[str] = None

    class Settings:
        name = METADATAFIELDS_COLLECTION

    class Config:
        json_encoders = {
            PydanticObjectId: str,  
            datetime: lambda v: v.isoformat(),  
        }

class Filter(BaseModel):
    entity: Optional[str] = Query(None, description="Filter by entity")
    platform: Optional[str] = Query(None, description="Filter by platform")
