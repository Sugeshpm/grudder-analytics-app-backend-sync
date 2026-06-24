
"""This module contains the service class for creatives."""


from app.database.models.meta.creatives import Creative
from app.database.connection import serialize_document
import httpx
import asyncio
import json
from app.config.env import META_BASE_URL, META_VERSION
from bson import ObjectId
from datetime import timezone, datetime
from app.database.models.meta.entity_metadata import AdMetadata 
from app.config.logger import custom_logger
from typing import Optional

logger = custom_logger()

class CreativeServices:
    MAX_BATCH_SIZE = 50
    RETRIES = 5
    RETRY_DELAY = 15
    TIMEOUT_DURATION = 360  

    def __init__(self):
        pass

    async def get_creative_data(
        self,
        integrationId: str,
        access_token: str,
        active_identities_id: list[str],
    ):
        """
        Function to fetch all creative data.
        """

        try:
            base_url = f"{META_BASE_URL}/{META_VERSION}"
            max_batch_size = 50
            retries = 5
            retry_delay = 15

            creative_data = []
            total_batches = 0
            total_urls = 0
            timeout_duration = 360  

            async with httpx.AsyncClient(timeout=timeout_duration) as client:
                for i in range(0, len(active_identities_id), max_batch_size):
                    batch_active_identifier_ids = active_identities_id[i:i + max_batch_size]
                    
                    identifier_ids_str = ",".join(batch_active_identifier_ids)
                    relative_url = f"?ids={identifier_ids_str}&fields=creative{{name,status,object_type,title,video_id,image_hash,asset_feed_spec,account_id,object_story_spec}}"
                    complete_url = f"{base_url}{relative_url}"

                    retry_count = 0
                    while retry_count < retries:
                        try:
                            batch_payload = {
                                "access_token": access_token,
                                "batch": [
                                    {
                                        "method": "GET",
                                        "relative_url": relative_url
                                    }
                                ]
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
                                return {"error": "API error encountered."}, 500

                            if batch_responses and batch_responses[0].get("code") == 200:
                                data = json.loads(batch_responses[0]["body"])
                                for idx, creative in enumerate(data.values()):
                                    creative_data.append({batch_active_identifier_ids[idx]: creative})
                            else:
                                logger.error(f"Error Response for identifiers {batch_active_identifier_ids}: {batch_responses}")

                            break  

                        except httpx.RequestError as e:
                            logger.error(f"Network issue: {e}")
                            logger.info("Pausing for 5 minutes before retrying...")
                            await asyncio.sleep(5 * 60)
                            retry_count += 1
                        except Exception as e:
                            logger.error(f"Unexpected error: {e}")
                            return {"error": f"An error occurred: {str(e)}"}, 500

                    total_batches += 1
                    total_urls += len(batch_active_identifier_ids)

                    await asyncio.sleep(1)  

            # logger.info(f"Total {total_batches} batch API requests sent with {total_urls} URLs for creative data retrieval.")
        
        except Exception as e:
            logger.error(f"Error in get_creative_data function: {e}")
            return {"error": f"An error occurred: {str(e)}"}, 500

        # logger.info(f"Creative data fetched successfully for integrationId {integrationId}")    
        return creative_data


    async def store_creative_data(self, integrationId: str, platform_id:str, creative_data: list[dict]):
        """
        Function to store creative data in the database.
        """
        try:
            platform = ObjectId(platform_id)
            integrationId = ObjectId(integrationId)

            inserted_count = 0
            updated_count = 0
            all_matching_ad_ids = 0
            all_non_matching_ad_ids = 0

            for creative in creative_data:
                for ad_id, creative_details in creative.items():

                    creative_info = creative_details.get('creative', {})
                    creative_id = creative_info.get('id')

                    # Find the matching ad entities for the creative
                    ad_entities = await AdMetadata.find({
                        'platform_data.adcreatives.data.id': creative_id,
                        'integrationId': integrationId
                    }).to_list(length=None)
                    
                    matching_ad_ids = len(ad_entities)
                    non_matching_ad_ids = max(0, len(creative_details.get('ad_ids', [])) - matching_ad_ids)

                    all_matching_ad_ids += matching_ad_ids
                    all_non_matching_ad_ids += non_matching_ad_ids

                    ad_ids = [ad_entity.id for ad_entity in ad_entities]

                    filter_query = {
                        "creative_id": creative_id,
                        "integrationId": integrationId
                    }

                    existing_creative = await Creative.find_one(filter_query)

                    if not existing_creative:
                        new_creative_data = Creative(
                            creative_id=creative_id,
                            name=creative_info.get('name'),
                            platform=platform,
                            integrationId=integrationId,
                            status=creative_info.get('status'),
                            object_type=creative_info.get('object_type'),
                            title=creative_info.get('title', ''),
                            adId=ad_ids,
                            createdAt=datetime.now(timezone.utc),
                            updatedAt=datetime.now(timezone.utc)
                        )

                        if 'video_id' in creative_info:
                            new_creative_data.video_id = creative_info.get('video_id')
                        if 'image_hash' in creative_info:
                            new_creative_data.image_hash = creative_info.get('image_hash')
                        if 'asset_feed_spec' in creative_info:
                            new_creative_data.asset_feed_spec = creative_info.get('asset_feed_spec')
                        if 'object_story_spec' in creative_info:
                            new_creative_data.object_story_spec = creative_info.get('object_story_spec')

                        await new_creative_data.insert()
                        inserted_count += 1
                    else:
                        await existing_creative.update(
                            {
                                "$set": {
                                    "name": creative_info.get('name'),
                                    "platform": platform,
                                    "integrationId": integrationId,
                                    "status": creative_info.get('status'),
                                    "object_type": creative_info.get('object_type'),
                                    "title": creative_info.get('title', ''),
                                    "adId": ad_ids,
                                    "updatedAt": datetime.now(timezone.utc)
                                }
                            }
                        )

                        if 'video_id' in creative_info:
                            await existing_creative.update(
                                {"$set": {"video_id": creative_info.get('video_id')}}
                            )
                        if 'image_hash' in creative_info:
                            await existing_creative.update(
                                {"$set": {"image_hash": creative_info.get('image_hash')}}
                            )
                        if 'asset_feed_spec' in creative_info:
                            await existing_creative.update(
                                {"$set": {"asset_feed_spec": creative_info.get('asset_feed_spec')}}
                            )
                        if 'object_story_spec' in creative_info:
                            await existing_creative.update(
                                {"$set": {"object_story_spec": creative_info.get('object_story_spec')}}
                            )
                        updated_count += 1

            logger.info(f"📥 Inserted {inserted_count} and updated 🔄 {updated_count} creatives for {integrationId}.")
            logger.info(f"✅ found {all_matching_ad_ids} matching ad_ids and ❌ {all_non_matching_ad_ids} non-matching ad_ids.")

        except Exception as e:
            logger.error(f"Error while storing creative data: {e}")




