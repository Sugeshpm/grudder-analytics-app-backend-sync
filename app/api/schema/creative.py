"""This module contains the schema for the creative request."""

from typing import List
from pydantic import BaseModel
from typing import Optional


class CreativeRequest(BaseModel):

    integrationId: str
    access_token: str
    active_identities_id: Optional[List[str]]
    platform_id: Optional[str]