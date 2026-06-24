import asyncio
from typing import Any
from app.database.models.common.webhook_scheduler import WebhookScheduler
from bson import ObjectId
from pydantic import BaseModel
from motor.motor_asyncio import AsyncIOMotorClient
from beanie import init_beanie

# Configuration
from app.config.env import MONGO_URI, DATABASE

# Common Models
from app.database.models.common.integration import Integration
from app.database.models.common.entity import Entity
from app.database.models.common.insight_fields import InsightField
from app.database.models.common.entity_fields import EntityField
from app.database.models.common.sync_log import SyncLog
from app.database.models.common.jobs import Job
from app.database.models.common.platform import Platform

# Meta Models
from app.database.models.meta.entity_metadata import (
    EntityMetadata, CampaignMetadata, AdsetMetadata, AdMetadata
)
from app.database.models.meta.insights import EntityInsights
from app.database.models.meta.creatives import Creative
from app.database.models.meta.assets import Assets

# Google Models
from app.database.models.google.entity_metadata import (
    GoogleCampaignMetadata, GoogleEntityMetadata, GoogleAdgroupMetadata
)
from app.database.models.google.insights import GoogleEntityInsights


_client = None

async def initialize_connection():
    global _client
    if _client is None:
        _client = AsyncIOMotorClient(
            MONGO_URI,
            connectTimeoutMS=300000
        )
    database = _client[DATABASE]
    
    await init_beanie(database, document_models=[Integration, Entity, EntityField, InsightField, CampaignMetadata, AdsetMetadata, AdMetadata, EntityMetadata , EntityInsights, Creative, Assets, SyncLog, GoogleCampaignMetadata, GoogleAdgroupMetadata, GoogleEntityMetadata, GoogleEntityInsights, Job, Platform, WebhookScheduler])
    return database

async def serialize_document(document: Any) -> Any:
    """
    Recursively converts ObjectId fields to strings in any document asynchronously.
    """
    if isinstance(document, dict):
        return {key: await serialize_document(value) for key, value in document.items()}
    elif isinstance(document, list):
        return await asyncio.gather(*(serialize_document(item) for item in document))
    elif isinstance(document, ObjectId):
        return str(document)
    elif isinstance(document, BaseModel):  
        return await serialize_document(document.model_dump())
    else:
        return document