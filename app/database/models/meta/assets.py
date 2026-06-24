"""Model for Asset Collection in the database"""

from typing import List, Optional, Dict, Union
from datetime import datetime
from beanie import Document, PydanticObjectId
from pydantic import Field, BaseModel
from bson import ObjectId
from enum import Enum
from app.config.env import ASSET_COLLECTION

    
class ImageAsset(BaseModel):
    hash: Optional[str] = None
    phash: Optional[str] = None
    permalink_url: Optional[str] = None
    created_time: Optional[str] = None
    status: Optional[str] = None
    name: Optional[str] = None
    id: Optional[str] = None
    is_associated_creatives_in_adgroups: Optional[bool] = None


class VideoAsset(BaseModel):
    id: Optional[str] = None
    picture: Optional[str] = None
    source: Optional[str] = None
    phash: Optional[str] = None
    status: Optional[Dict] = None
    title: Optional[str] = None
    created_time: Optional[str] = None
    embeddable: Optional[bool] = None
    embed_html: Optional[str] = None

class InstagramAsset(BaseModel):
    id: Optional[str] = None
    media_url: Optional[str] = None
    video_title: Optional[str] = None
    phash: Optional[str] = None
    shortcode: Optional[str] = None
    timestamp: Optional[str] = None
    caption: Optional[str] = None
    media_product_type: Optional[str] = None
    media_type: Optional[str] = None
    permalink: Optional[str] = None
    username: Optional[str] = None
    thumbnail_url: Optional[str] = None
    effective_instagram_media_id: Optional[str] = None
    unique_effective_object_story_id: Optional[str] = None
    effective_object_story_id: Optional[str] = None
    


class Assets(Document):
    creativeIds: Optional[List[PydanticObjectId]] = None
    assets: Union[ImageAsset, VideoAsset, InstagramAsset]
    integrationId: PydanticObjectId
    platform: PydanticObjectId
    createdAt: datetime
    updatedAt: datetime
    type: str 


    class Settings:
        name = ASSET_COLLECTION


