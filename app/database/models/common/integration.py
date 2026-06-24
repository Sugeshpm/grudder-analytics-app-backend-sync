""" Integration model for the application."""


from pydantic import BaseModel, Field
from fastapi import Query
from typing import Optional
from datetime import datetime
from beanie import Document, PydanticObjectId
from app.config.env import INTEGRATION_COLLECTION


class SyncProgress(BaseModel):
    level: Optional[str] = None  # Campaign, Adset, Ad, or Adgroup
    step: Optional[str] = None  # fetch_info, store_info, fetch_insight, store_insight
    total: Optional[int] = None  # Total items to process in this step
    completed: Optional[int] = None  # Items completed in this step

class Integration(Document, BaseModel):
    id: PydanticObjectId = Field(alias="_id")
    accountId: str  
    manager_id: Optional[str] = None
    name: Optional[str] = None  
    organizationId: PydanticObjectId  
    platform: PydanticObjectId  
    status: Optional[bool] = None
    accessToken: Optional[str] = None
    refreshToken: Optional[str] = None  
    tokenStatus: Optional[bool] = None 
    lastSyncAt: Optional[datetime] = None 
    syncStartDate: Optional[datetime] = None 
    syncStatus: Optional[str] = None 
    createdAt: Optional[datetime] = None 
    updatedAt: Optional[datetime] = None 
    syncProgress: Optional[SyncProgress] = None

    class Settings:
        name = INTEGRATION_COLLECTION

    class Config:
        json_encoders = {
            PydanticObjectId: str,
            datetime: lambda v: v.isoformat(),
        }

class Filter(BaseModel):
    name: Optional[str] = Query(None, description="Filter by user name")
    platform: Optional[str] = Query(None, description="Filter by platform")
    organizationId: Optional[str] = Query(None, description="Filter by organizationId")
    accountId: Optional[str] = Query(None, description="Filter by accountId")
    syncStatus: Optional[str] = Query(None, description="Filter by syncStatus")
    tokenStatus: Optional[str] = Query(None, description="Filter by tokenStatus")
    status : Optional[bool] = Query(None, description="Filter by status")
