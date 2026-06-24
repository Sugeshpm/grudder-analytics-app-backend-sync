"""This module defines the schema for the entity insights request."""

from typing import List, Optional
from pydantic import BaseModel

class EntityInsightsRequest(BaseModel):
    entity_id: str
    platform_id: str
    integrationId: str
    access_token: str
    active_identities_id: List[str]
    onboarded_date: Optional[str] = None
    current_date: Optional[str] = None
    start_date: Optional[str] = None
    end_date: Optional[str] = None
    last_sync_date: Optional[str] = None


class GoogleEntityInsightsRequest(BaseModel):
    integrationId: Optional[str]
    entity_id: Optional[str]
    platform_id: Optional[str]
    onboarded_date: Optional[str] = None
    start_date: Optional[str] = None
    end_date: Optional[str] = None
    current_date: Optional[str] = None
    access_token: Optional[str] 
    last_sync_date: Optional[str] = None
