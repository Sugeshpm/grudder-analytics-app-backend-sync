"""Services for ImageAsset model."""

from app.database.models.meta.assets import ImageAsset, Assets
from app.database.enums.assets_enums import AssetType
from app.database.models.meta.creatives import Creative
from app.services.common.integration_services import IntegrationServices
from typing import Optional, List
import httpx
import traceback
from datetime import datetime, timezone
from bson import ObjectId
import asyncio
import json
from app.config.env import META_BASE_URL, META_VERSION
from app.config.logger import custom_logger
from app.services.common.s3_service.s3_service_class import S3Service
logger = custom_logger()

class ImageServices:
    def __init__(self):
        self.integration_services = IntegrationServices()
        self.s3_service = S3Service()

    async def get_image_hash(self, integrationId: str) -> List[str]:
        integration_id_obj = ObjectId(integrationId)
        creatives = await Creative.find({"integrationId": integration_id_obj}).to_list(None)
        image_hash = set()  

        for creative in creatives:
            if creative.image_hash:
                image_hash.add(creative.image_hash)

            asset_feed_spec = creative.asset_feed_spec or {}
            for images in asset_feed_spec.get("images", []):
                if images.get("hash"):
                    image_hash.add(images["hash"])

            object_story_spec = creative.object_story_spec or {}
            video_data = object_story_spec.get("video_data", {})
            if video_data.get("image_hash"):
                image_hash.add(video_data["image_hash"])
                
        unique_image_hash = list(set(image_hash))
        return unique_image_hash 

    async def get_image_data(self, integrationId: str, access_token: str, image_hash: List[str]) -> List[dict]:
        """Fetches image data using Facebook Batch API asynchronously."""
        try:
            integration_details = await self.integration_services.get_by_id(integrationId)
            account_id = integration_details["accountId"]
            base_url = f"{META_BASE_URL}/{META_VERSION}"
            
            max_hashes_per_url = 50  
            max_urls_per_batch = 50 
            retries = 5
            retry_delay = 15
            timeout_duration = 360

            ad_images = []
            total_batches = 0
            total_urls = 0

            async with httpx.AsyncClient(timeout=timeout_duration) as client:
                relative_urls = [
                    {
                        "method": "GET",
                        "relative_url": f"/act_{account_id}/adimages?fields=id,name,hash,permalink_url,created_time,status&limit=50&hashes=['" + "','".join(image_hash[i:i + max_hashes_per_url]) + "']"
                    }
                    for i in range(0, len(image_hash), max_hashes_per_url)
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
                                    
                                    ad_images.extend(data.get("data", []))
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

            return ad_images

        except Exception as e:
            logger.error(f"Error in fetching image data: {e}")
            return []
        
    
    async def store_image_data(self, integrationId: str, platform_id: str,  ad_images: list[dict]):
    
            integrationId = ObjectId(integrationId)
            platform = ObjectId(platform_id)
            stored_images = 0
            updated_images = 0
            # grouped_images = {}
            #images_without_creatives = []
            try:
                for image in ad_images:
                    try:
                        image_id = image.get("id")
                        if not image_id:
                            logger.warning(f"Image ID not found in image data for integrationId {integrationId}")
                            continue

                        image_hash = image.get("hash")
                        
                        creative_docs = await Creative.find({
                            "integrationId": integrationId,
                            "$or": [
                                {"image_hash": image_hash},
                                {"asset_feed_spec.images.hash": image_hash},
                                {"object_story_spec.video_data.image_hash": image_hash}
                            ]
                        }).to_list()
                        
                        creative_ids = [creative_doc.id for creative_doc in creative_docs]
                        is_existing_asset = await Assets.find_one({
                            "assets.id": image_id,
                            "integrationId": integrationId,
                            "type": AssetType.IMAGE.value,
                            "creativeIds": {"$in": [creative_doc.id for creative_doc in creative_docs]}
                        })
                        
                        if is_existing_asset:
                            logger.info(f"Asset for image {image_id} already exists under creatives {creative_ids} in integrationId {integrationId}")
                            updated_images += 1
                            continue
                        
                        uploaded_file = await self.s3_service.upload_file_from_url(image.get("permalink_url"), f"{integrationId}/images/{image_id}")
                        
                        asset_data = {
                                "id": image_id,
                                "name": image.get("name"),
                                "permalink_url": uploaded_file.get("url"),
                                "status": image.get("status"),
                                "created_time": image.get("created_time"),
                                "hash": image_hash,
                            }
                        
                        
                       
                        new_entry = Assets(
                                creativeIds=creative_ids,
                                assets=asset_data,
                                createdAt=datetime.now(timezone.utc),
                                updatedAt=datetime.now(timezone.utc),
                                platform=platform,
                                integrationId=integrationId,
                                type=AssetType.IMAGE.value
                            )
                        await new_entry.insert()
                        stored_images += 1
                            
                            
                            
                        continue
                        
                        # asset_data = {
                        #     "id": image_id,
                        #     "name": image.get("name"),
                        #     "permalink_url": image.get("permalink_url"),
                        #     "status": image.get("status"),
                        #     "created_time": image.get("created_time"),
                        #     "hash": image_hash,
                        # }

                        # creative_docs = []
                        # if image_hash:
                        #     creative_docs = await Creative.find({
                        #         "integrationId": integrationId,
                        #         "$or": [
                        #             {"image_hash": image_hash},
                        #             {"asset_feed_spec.images.hash": image_hash},
                        #             {"object_story_spec.video_data.image_hash": image_hash}
                        #         ]
                        #     }).to_list()

                        # # If no creative found, simply create an asset document without creative reference
                        # if not creative_docs or len(creative_docs) == 0:
                        #     # asset without creative reference, check if exists (by image id and integration)
                        #     exists = await Assets.find_one({
                        #         "assets.id": image_id,
                        #         "integrationId": integrationId,
                        #         "type": AssetType.IMAGE.value,
                        #         "creativeId": None
                        #     })
                        #     if not exists:
                        #         new_entry = Assets(
                        #             creativeId=None,
                        #             assets=[asset_data],
                        #             createdAt=datetime.now(timezone.utc),
                        #             updatedAt=datetime.now(timezone.utc),
                        #             platform=platform,
                        #             integrationId=integrationId,
                        #             type=AssetType.IMAGE.value
                        #         )
                        #         await new_entry.insert()
                        #         stored_images += 1
                        #     else:
                        #         logger.info(f"Asset for image {image_id} without creative already exists in integrationId {integrationId}")
                        #     continue

                        # # If there are one or more creatives found, associate with each one if not already present
                        # creative_ids = [creative_doc.id for creative_doc in creative_docs]

                        # filter_query = {
                        #     "creativeIds": {"$all": creative_ids},
                        #     "integrationId": integrationId,
                        #     "type": AssetType.IMAGE.value,
                        #     "platform": platform
                        # }
                        # existing_entry = await Assets.find_one(filter_query)
                        # if existing_entry:
                        #     # Check if this image/asset is already included
                        #     assets = existing_entry.assets if hasattr(existing_entry, 'assets') else existing_entry.get('assets', [])
                        #     already_present = any(asset.get("id") == image_id for asset in assets)
                        #     if not already_present:
                        #         assets.append(asset_data)
                        #         await existing_entry.update({
                        #             "$set": {
                        #                 "assets": assets,
                        #                 "updatedAt": datetime.now(timezone.utc)
                        #             }
                        #         })
                        #         updated_images += 1
                        #     else:
                        #         logger.info(f"Asset for image {image_id} already exists under creatives {creative_ids} in integrationId {integrationId}")
                        # else:
                        #     # No entry, create one with all creativeIds
                        #     new_entry = Assets(
                        #         creativeIds=creative_ids,
                        #         assets=[asset_data],
                        #         createdAt=datetime.now(timezone.utc),
                        #         updatedAt=datetime.now(timezone.utc),
                        #         platform=platform,
                        #         integrationId=integrationId,
                        #         type=AssetType.IMAGE.value
                        #     )
                        #     await new_entry.insert()
                        #     stored_images += 1

                    except Exception as e:
                        logger.error(f"Error processing image with ID {image.get('id', '<unknown>')}: {e}")
                        continue

                logger.info(f"📥 Inserted {stored_images} images, and 🔄 updated {updated_images} images.")
            except Exception as e:
                error_traceback = traceback.format_exc()
                raise Exception(f"An error occurred: {str(e)}\nTraceback: {error_traceback}")
        


