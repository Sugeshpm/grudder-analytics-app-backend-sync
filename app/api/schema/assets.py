"""This module contains the pydantic schema for the assets API."""

from pydantic import BaseModel
from typing import Optional

class ImageRequest(BaseModel):
    integrationId: str
    access_token: Optional[str]
    image_hash: Optional[list]
    platform_id: Optional[str]


class VideoRequest(BaseModel):
    integrationId: str
    access_token: Optional[str]
    video_ids: Optional[list]
    platform_id: Optional[str]


class CarouselRequest(BaseModel):
    integrationId: str
    access_token: Optional[str]
    carousel_image_hash: Optional[list]
    platform_id: Optional[str]