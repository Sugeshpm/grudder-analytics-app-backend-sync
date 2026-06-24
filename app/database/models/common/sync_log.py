""" Sync log Model """

from typing import List, Optional
from datetime import datetime
from beanie import Document, PydanticObjectId
from pydantic import BaseModel
from app.config.env import SYNC_LOG_COLLECTION

class Entitylogs(BaseModel):
    entity_name: Optional[str] = None
    last_sync_at: Optional[datetime] = None
    status: Optional[str] = None


class SyncLog(Document):
    integrationId: Optional[PydanticObjectId] = None
    logs: Optional[List[Entitylogs]] = None
    createdAt: Optional[datetime] = None
    updatedAt: Optional[datetime] = None
    platformId: Optional[PydanticObjectId] = None

    class Settings:
        name = SYNC_LOG_COLLECTION

class Filter(BaseModel):
    integrationId: Optional[str] = None
    platformId: Optional[str] = None