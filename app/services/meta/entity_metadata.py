"""This module contains the services for fetching and storing entity metadata."""

from app.services.common.integration_services import IntegrationServices
from app.services.common.entity_services import EntityServices
from app.config.env import META_BASE_URL, META_VERSION
import httpx
from typing import Optional
from app.services.common.entity_field_services import EntityFieldServices
from app.config.logger import custom_logger
import json
import asyncio
from bson import ObjectId
from datetime import datetime
from app.database.models.meta.entity_metadata import EntityMetadata, CampaignMetadata, AdsetMetadata, AdMetadata 
from app.utils.data_utils import DataUtils
from app.database.models.meta.assets import ImageAsset, Assets
from app.utils.sync_utils import SyncUtils

logger = custom_logger()


class EntityMetadataServices:
    BASE_URL = f"{META_BASE_URL}/{META_VERSION}/"
    ENTITY_MAPPING = {"campaign": "campaign", "adset": "adset", "ad": "ad"}

    def __init__(self):
        self.integration_services = IntegrationServices()
        self.entity_services = EntityServices()
        self.entity_field_services = EntityFieldServices()
        self.data_utils = DataUtils()
        self.sync_utils = SyncUtils()


    async def get_entity_info(self, entity_id: str, platform_id: str, integrationId: str, access_token: str, active_identities_id: list[str]):
        """
        Fetch entity info.
        """
        try:
            entity_details = await self.entity_services.get_by_id(entity_id)
            integration_details = await self.integration_services.get_by_id(integrationId)
            entity_name = entity_details["name"]
            
            entity_type = self.ENTITY_MAPPING.get(entity_name)
            if not entity_type:
                logger.error(f"Unknown entity name: {entity_name}")
                raise ValueError(f"Unknown entity name: {entity_name}")

            entity_fields = await self.entity_field_services.get_all({"entity": entity_id, "platform": platform_id})
        
            if not entity_fields:
                logger.error(f"No fields found for entity {entity_id} on platform {platform_id}")
                return []

            field_names = [field["name"] for field in entity_fields[0]["fields"]]
            fields_str = ",".join(field_names)

            retries, retry_delay, max_batch_size, timeout_duration = 25, 15, 50, 360
            entity_info, total_batches, total_urls = [], 0, 0

            async with httpx.AsyncClient(timeout=timeout_duration) as client:
                for i in range(0, len(active_identities_id), max_batch_size):
                    batch_active_identities = active_identities_id[i : i + max_batch_size]
                    num_urls = len(batch_active_identities)
                    total_urls += num_urls
                    identities = ",".join(str(identities_id) for identities_id in batch_active_identities)

                    batch_requests = [{"method": "GET", "relative_url": f"?ids={identities}&fields={fields_str}"}]

                    for retry_count in range(retries):
                        try:
                            response = await client.post(self.BASE_URL, json={"access_token": access_token, "batch": batch_requests})
                            response.raise_for_status()
                            batch_response_data = response.json()

                            if not batch_response_data:
                                logger.error("Empty batch response received")
                                break

                            for entity_response in batch_response_data:
                                if isinstance(entity_response, dict) and entity_response.get("code") == 200:
                                    data = json.loads(entity_response["body"])
                                    if "id" in data:
                                        data[entity_type] = data.pop("id")

                                    headers = {h["name"]: h["value"] for h in entity_response.get("headers", []) if isinstance(h, dict)}
                                    etag = headers.get("ETag", "").strip('"')  
                                    data["etag"] = etag
                                    entity_info.append(data)
                                else:
                                    logger.error(f"Invalid entity response or error: {entity_response}")

                            total_batches += 1
                            break  

                        except (httpx.HTTPStatusError, httpx.RequestError) as e:
                            logger.error(f"HTTP error: {str(e)} - Retry {retry_count + 1}/{retries}")
                            await asyncio.sleep(retry_delay)
                        except Exception as e:
                            logger.error(f"Unexpected error: {str(e)}")
                            break
                    else:
                        logger.error("Exceeded max retries for batch requests")

            logger.info(f"Processed {total_batches} batches, {total_urls} URLs")
            return entity_info

        except Exception as e:
            logger.error(f"An error occurred: {str(e)}")
            raise


    async def store_entity_info(self, integrationId, entity_id, platform_id, entity_info: list[dict], progress_callback=None):
        """
        Store entity info.
        
        Args:
            integrationId: Integration ID
            entity_id: Entity ID
            platform_id: Platform ID
            entity_info: List of entity info batches
            progress_callback: Optional async callback function(completed, total) for progress updates
        """
        try:
            integrationId = ObjectId(integrationId)
            platform = ObjectId(platform_id)
            current_date = datetime.now()

            entity_details = await self.entity_services.get_by_id(entity_id)
            integration_details = await self.integration_services.get_by_id(integrationId)

            if not entity_details:
                raise ValueError(f"Entity with entity_id {entity_id} not found!")

            organizationId = ObjectId(integration_details["organizationId"])
            entity_name = entity_details["name"]
            entityId = entity_details["id"]
            entityId = ObjectId(entityId)

            async def upsert_metadata(model, query, insert_data):
                """ Helper function to upsert metadata into MongoDB """
                existing_entry = await model.find_one(query)
                if not existing_entry:
                    await model(**insert_data).insert()
                else:
                    await existing_entry.update({"$set": {**insert_data, "updatedAt": current_date}})

            campaign_cache = {}
            adset_cache = {}
            
            # Calculate total items for progress tracking
            total_items = sum(len([k for k in batch.keys() if k != "etag"]) for batch in entity_info)
            completed_items = 0

            for batch in entity_info:
                etag = batch.get("etag")

                for entity_id, details in batch.items():
                    if entity_id == "etag":
                        continue

                    platform_data = {
                        k: v for k, v in details.items()
                        if k not in ["name", "campaign_id", "adset_id", "ad_id", "etag", "id"]
                    }

                    if entity_name == "campaign":
                        await upsert_metadata(
                            CampaignMetadata,
                            {"campaign_id": entity_id, "integrationId": integrationId},
                            {
                                "entity": entityId,
                                "integrationId": integrationId,
                                "organizationId": organizationId,
                                "platform": platform,
                                "name": details["name"],
                                "campaign_id": entity_id,
                                "platform_data": platform_data,
                                "etag": etag,
                            },
                        )

                    elif entity_name == "adset":
                        campaign_id = details.get("campaign_id")
                        if campaign_id not in campaign_cache:
                            campaign_cache[campaign_id] = await CampaignMetadata.find_one({"campaign_id": campaign_id, "integrationId": integrationId})
                        campaign = campaign_cache[campaign_id]

                        if not campaign:
                            raise ValueError(f"Campaign with campaign_id {campaign_id} not found!")

                        await upsert_metadata(
                            AdsetMetadata,
                            {"adset_id": entity_id, "integrationId": integrationId},
                            {
                                "entity": entityId,
                                "integrationId": integrationId,
                                "organizationId": organizationId,
                                "platform": platform,
                                "name": details["name"],
                                "campaignId": campaign.id,
                                "adset_id": entity_id,
                                "platform_data": platform_data,
                                "etag": etag,
                            },
                        )

                    elif entity_name == "ad":
                        campaign_id = details.get("campaign_id")
                        adset_id = details.get("adset_id")

                        if campaign_id not in campaign_cache:
                            campaign_cache[campaign_id] = await CampaignMetadata.find_one({"campaign_id": campaign_id, "integrationId": integrationId})
                        campaign = campaign_cache[campaign_id]

                        
                        if adset_id not in adset_cache:
                            adset_cache[adset_id] = await AdsetMetadata.find_one({"adset_id": adset_id, "integrationId": integrationId})
                        adset = adset_cache[adset_id]

                        # if not campaign:
                        #     raise ValueError(f"Campaign with campaign_id {campaign_id} not found!")
                        # if not adset:
                        #     raise ValueError(f"Adset with adset_id {adset_id} not found!")
                        video_assets, asset_type, image_assets = await self.sync_utils.get_asset_id_to_meta_ads(integrationId, platform, platform_data)
                        logger.info(f"Asset ID for ad {entity_id} in integration {integrationId}: {len(video_assets)} video assets found, {len(image_assets)} image assets found")
                        platform_data["video_assets"] = video_assets
                        platform_data["asset_type"] = asset_type
                        platform_data["image_assets"] = image_assets
                        
                        if not video_assets and not image_assets:
                            platform_data = await self.sync_utils.extend_thumbnail_url_with_s3_url(platform_data, integrationId)
                            
                        if campaign and adset :

                            await upsert_metadata(
                                AdMetadata,
                                {"ad_id": entity_id, "integrationId": integrationId},
                                {
                                    "entity": entityId,
                                    "integrationId": integrationId,
                                    "organizationId": organizationId,
                                    "platform": platform,
                                    "name": details["name"],
                                    "ad_id": entity_id,
                                    "campaignId": campaign.id,
                                    "adsetId": adset.id,
                                    "platform_data": platform_data,
                                    "etag": etag,
                                    
                                },
                            )
                    
                    # Update progress after each item
                    completed_items += 1
                    if progress_callback:
                        await progress_callback(completed_items, total_items)

        except Exception as e:
            logger.error(f"Error storing {entity_name} data: {str(e)}", exc_info=True)
            raise