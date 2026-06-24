"""This module contains the schema for the entity metadata request."""

from typing import List
from pydantic import BaseModel


class EntityInfoRequest(BaseModel):
    entity_id: str
    platform_id: str
    integrationId: str
    access_token: str
    active_identities_id: List[str]