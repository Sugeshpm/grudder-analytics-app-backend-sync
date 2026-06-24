
"""Services for CarouselAsset model."""

from app.database.models.meta.assets import Assets
from app.database.enums.assets_enums import AssetType
from app.database.models.meta.creatives import Creative
from app.services.common.integration_services import IntegrationServices
from typing import List
import traceback
import httpx
import asyncio
import json
from datetime import datetime, timezone
from bson import ObjectId
from app.config.env import META_BASE_URL, META_VERSION
from app.config.logger import custom_logger

logger = custom_logger()

class CarouselAssetServices:
    def __init__(self):
        self.integration_services = IntegrationServices()

    async def get_carousel_image_hash(self, integrationId: str) -> List[str]:
        integration_id_obj = ObjectId(integrationId)
        creatives = await Creative.find({"integrationId": integration_id_obj}).to_list(None)
        carousel_image_hash = set()  

        for creative in creatives:
            if creative.image_hash:
                continue

            asset_feed_spec = creative.asset_feed_spec or {}
            
            for image in asset_feed_spec.get("images", []):
                if image.get("hash"):
                    break

            object_story_spec = creative.object_story_spec or {}
            video_data = object_story_spec.get("video_data", {})
            if video_data.get("image_hash"):
                continue  

            link_data = object_story_spec.get("link_data", {})
            if link_data.get("image_hash"):
                carousel_image_hash.add(link_data["image_hash"])
                
            if link_data.get("child_attachments"):
                for child_attachment in link_data["child_attachments"]:
                    if child_attachment.get("image_hash"):
                        carousel_image_hash.add(child_attachment["image_hash"])

        return list(carousel_image_hash)
    
    async def get_carousel_data(self, integrationId: str, access_token: str, carousel_image_hash: List[str]) -> List[dict]:
        """Fetches carousel image data using Facebook Batch API asynchronously."""
        try:
            integration_details = await self.integration_services.get_by_id(integrationId)
            account_id = integration_details["accountId"]
            base_url = f"{META_BASE_URL}/{META_VERSION}"
            
            max_hashes_per_url = 50  
            max_urls_per_batch = 50 
            retries = 5
            retry_delay = 15
            timeout_duration = 360

            ad_carousel = []
            total_batches = 0
            total_urls = 0

            async with httpx.AsyncClient(timeout=timeout_duration) as client:
                relative_urls = [
                    {
                        "method": "GET",
                        "relative_url": f"/act_{account_id}/adimages?fields=id,name,hash,permalink_url,created_time,status&limit=50&hashes=['" + "','".join(carousel_image_hash[i:i + max_hashes_per_url]) + "']"
                    }
                    for i in range(0, len(carousel_image_hash), max_hashes_per_url)
                ]

                for j in range(0, len(relative_urls), max_urls_per_batch):
                    batch = relative_urls[j:j + max_urls_per_batch]
                    retry_count = 0
                    
                    while retry_count < retries:
                        try:
                            batch_payload = {
                                "access_token": access_token,
                                "batch": batch
                            }

                            response = await client.post(base_url, json=batch_payload)

                            if response.status_code != 200:
                                logger.error(f"Non-200 status code received: {response.status_code}")
                                retry_count += 1
                                await asyncio.sleep(retry_delay)
                                continue

                            batch_responses = response.json()

                            if isinstance(batch_responses, dict) and batch_responses.get("error"):
                                logger.error(f"Facebook API Error: {batch_responses['error'].get('message')}")
                                return []

                            for k, batch_response in enumerate(batch_responses):
                                if batch_response.get("code") == 200:
                                    data = json.loads(batch_response["body"])
                            
                                    ad_carousel.extend(data.get("data", []))
                                else:
                                    logger.error(f"Error Response for batch index {j + k}: {batch_response}")

                            break  

                        except httpx.RequestError as e:
                            logger.error(f"Network issue: {e}")
                            logger.info("Pausing for 5 minutes before retrying...")
                            await asyncio.sleep(5 * 60)
                            retry_count += 1
                        except Exception as e:
                            logger.error(f"Unexpected error: {e}")
                            return []

                    total_batches += 1
                    total_urls += len(batch)
                    await asyncio.sleep(1)

            return ad_carousel

        except Exception as e:
            logger.error(f"Error in get_carousel_data function: {e}")
            return []


    async def store_carousel_data(self, integrationId: str, platform_id: str, ad_carousel: list[dict]):
        """
        Store carousel image data in the database using creativeIds (similar to video/image store logic).
        """
        try:
            integrationId_obj = ObjectId(integrationId)
            platform_obj = ObjectId(platform_id)
            
            # Build the set of image IDs from ad_carousel
            image_ids = [img.get("id") for img in ad_carousel]
            
            filter_input = {
                "assets.id": {"$in": image_ids},
                "integrationId": integrationId_obj,
                "type": AssetType.IMAGE.value,
                "platform": platform_obj
            }
            
            # Query for existing assets with those image IDs
            existing_assets = await Assets.find(filter_input).to_list()
            logger.info(f"Existing assets: {len(existing_assets)}")
            
            # Create set of existing asset IDs for fast lookup
            existing_asset_ids = set()
            for asset in existing_assets:
                image_id = getattr(asset.assets, "id", None)
                if image_id:
                    existing_asset_ids.add(image_id)
            # Non-existing assets are those images not present in DB by their "id"
            non_existing_assets = [img for img in ad_carousel if img.get("id") not in existing_asset_ids]
            logger.info(f"Non-existing assets: {len(non_existing_assets)}")
            
            # --- handle update (update existing), then insert (non-existing) ---
            if existing_assets:
                for asset in existing_assets:
                    image_id = getattr(asset.assets, "id", None)
                    if not image_id:
                        logger.info(f"Image ID not found for asset: {asset}")
                        continue

                    # Find creativeIds for this image_hash (and all image_hash paths)
                    image_hash = getattr(asset.assets, "hash", None)
                    updatedCreativeIds = await Creative.find({
                        "$or": [
                            {"image_hash": image_hash},
                            {"asset_feed_spec.images.hash": image_hash},
                            {"object_story_spec.video_data.image_hash": image_hash},
                            {"object_story_spec.link_data.image_hash": image_hash},
                            {"object_story_spec.link_data.child_attachments.image_hash": image_hash}
                        ],
                        "integrationId": integrationId_obj
                    }).to_list()
                    creative_ids = [creative.id for creative in updatedCreativeIds]

                    # Find updated asset from input list
                    updated_asset = next((img for img in ad_carousel if img.get("id") == image_id), asset.assets.dict())
                    
                    await asset.update({
                        "$set": {
                            "creativeIds": creative_ids,
                            "assets": updated_asset,
                            "updatedAt": datetime.now(timezone.utc),
                            "type": AssetType.IMAGE.value,
                            "platform": platform_obj,
                            "integrationId": integrationId_obj
                        }
                    })
            else:
                logger.info(f"No existing assets found")

            if non_existing_assets:
                logger.info(f"Storing non-existing assets: {len(non_existing_assets)}")
                for img in non_existing_assets:
                    image_id = img.get("id")
                    image_hash = img.get("hash")
                    updatedCreativeIds = await Creative.find({
                        "$or": [
                            {"image_hash": image_hash},
                            {"asset_feed_spec.images.hash": image_hash},
                            {"object_story_spec.video_data.image_hash": image_hash},
                            {"object_story_spec.link_data.image_hash": image_hash},
                            {"object_story_spec.link_data.child_attachments.image_hash": image_hash}
                        ],
                        "integrationId": integrationId_obj
                    }).to_list()
                    creative_ids = [creative.id for creative in updatedCreativeIds]
                    if not creative_ids:
                        logger.info(f"No creative IDs found for image ID: {image_id} (hash: {image_hash})")
                        continue
                    
                    new_asset = Assets(
                        creativeIds=creative_ids,
                        assets=img,
                        createdAt=datetime.now(timezone.utc),
                        updatedAt=datetime.now(timezone.utc),
                        platform=platform_obj,
                        integrationId=integrationId_obj,
                        type=AssetType.IMAGE.value
                    )
                    await new_asset.insert()
            else:
                logger.info(f"No non-existing assets found")

        except Exception as e:
            logger.error(f"Error in storing carousel data: {e}")
            return False
        return True