""" This module contains the services for fetching and storing entity insights data. """

from app.services.common.integration_services import IntegrationServices
from app.services.common.entity_services import EntityServices
from app.config.env import META_BASE_URL, META_VERSION
import httpx
from typing import Optional
from app.config.logger import custom_logger
import json
import asyncio
from app.services.common.entity_insight_fields import InsightFieldServices
from bson import ObjectId
from datetime import datetime
from app.database.models.meta.entity_metadata import EntityMetadata, CampaignMetadata, AdsetMetadata, AdMetadata 
from app.database.models.meta.insights import EntityInsights
import traceback
from datetime import timedelta

logger = custom_logger()

class EntityInsightServices:
    BASE_URL = f"{META_BASE_URL}/{META_VERSION}/"
    ENTITY_MAPPING = {"campaign": "campaign", "adset": "adset", "ad": "ad"}

    def __init__(self):
        self.integration_services = IntegrationServices()
        self.entity_services = EntityServices()
        self.insight_field_services = InsightFieldServices()

    async def get_entity_insights(
        self,
        entity_id: str,
        platform_id: str,
        integrationId: str,
        access_token: str,
        active_identities_id: list[str],
        onboarded_date: Optional[str] = None,
        current_date: Optional[str] = None,
        start_date: Optional[str] = None,
        end_date: Optional[str] = None,
        last_sync_date: Optional[str] = None
    ):
        insights_data = []
        failed_entity_ids = []
        total_batches = 0  
        total_api_calls = 0  

        try:
            entity_details = await self.entity_services.get_by_id(entity_id)
            integration_details = await self.integration_services.get_by_id(integrationId)
            entity_name = entity_details["name"]

            entity_type = self.ENTITY_MAPPING.get(entity_name)
            if not entity_type:
                logger.error(f"Unknown entity name: {entity_name}")
                raise ValueError(f"Unknown entity name: {entity_name}")

            field_data = await self.insight_field_services.get_all({"platform": platform_id, "entity": entity_id})
            fields = ",".join([field["Field"] for field in field_data if field["isActive"]]) or "id,name"

            # Construct time range
            if last_sync_date and current_date:
                last_sync_date_dt = datetime.strptime(last_sync_date, '%Y-%m-%d')
                last24h = (last_sync_date_dt - timedelta(days=1)).strftime('%Y-%m-%d')
                time_range = {"since": last24h, "until": current_date}
            elif start_date and end_date:
                time_range = {"since": start_date, "until": end_date}
            else:
                time_range = {"since": onboarded_date, "until": current_date}

            batch_size = 50
            timeout = httpx.Timeout(300.0)
            max_retry_delay = 320  

            async def process_batch(entity_ids):
                nonlocal total_batches, total_api_calls
                batch_urls = [f"/{META_VERSION}/{eid}/insights?fields={fields}&time_range={json.dumps(time_range)}&time_increment=1&limit=1000" for eid in entity_ids]
                batch_payload = {
                    "access_token": access_token,
                    "batch": [{"method": "GET", "relative_url": url} for url in batch_urls]
                }


                try:
                    async with httpx.AsyncClient(timeout=timeout) as client:
                        response = await client.post(META_BASE_URL, json=batch_payload)
                        response.raise_for_status()
                        batch_responses = response.json()

                        for idx, batch_response in enumerate(batch_responses):
                            active_entity_id = entity_ids[idx]
                            if batch_response.get("code") == 200:
                                data = json.loads(batch_response["body"])
                                insights_data.append({active_entity_id: data})
                            else:
                                error_response = batch_response.get("body", "")
                                if "too many calls" in error_response.lower():
                                    logger.warning("Rate limiting detected. Pausing for 80 minutes...")
                                    await asyncio.sleep(80 * 60)
                                    logger.info("Resuming batch request after pause.")
                                else:
                                    logger.error(f"Batch request for entity ID {active_entity_id} failed. Error: {error_response}")
                                    failed_entity_ids.append(active_entity_id)

                    total_batches += 1
                    total_api_calls += 1  

                except httpx.HTTPStatusError as e:
                    logger.error(f"HTTP status error: {e}")
                    failed_entity_ids.extend(entity_ids)

            all_batches = [active_identities_id[i:i + batch_size] for i in range(0, len(active_identities_id), batch_size)]
            for batch in all_batches:
                await process_batch(batch)

            retry_attempts = 0
            max_retries = 40
            while failed_entity_ids and retry_attempts < max_retries:
                current_batch = failed_entity_ids[:batch_size]
                failed_entity_ids = failed_entity_ids[batch_size:]
                await process_batch(current_batch)

                retry_attempts += 1
                delay = min(2 ** retry_attempts * 60, max_retry_delay)
                logger.info(f"Retry attempt {retry_attempts} for failed entity IDs. Waiting {delay} seconds before next attempt.")
                await asyncio.sleep(delay)

            if failed_entity_ids:
                logger.error(f"Max retries reached. Remaining failed entity IDs: {failed_entity_ids}")

            return insights_data
        
        except httpx.HTTPStatusError as e:
            try:
                error_details = e.response.json()
                error_message = error_details.get("error", {}).get("message", "Unknown error")
                error_code = error_details.get("error", {}).get("code", "Unknown code")
                logger.error(f"HTTP error occurred: Code {error_code} - {error_message}")
            except Exception as parse_error:
                logger.error(f"HTTP error occurred: {e.response.status_code} - {e.response.text}. Additionally, failed to parse error details: {str(parse_error)}")
            raise

    async def store_entity_insights(self, integrationId: str, entity_id: str, platform_id: str, insights_data: list[dict], progress_callback=None):
        """ 
        Function to store insights data.
        
        Args:
            integrationId: Integration ID
            entity_id: Entity ID
            platform_id: Platform ID
            insights_data: List of insights data
            progress_callback: Optional async callback function(completed, total) for progress updates
        """
        try:
            integrationId = ObjectId(integrationId)
            platform = ObjectId(platform_id)
            entityId = ObjectId(entity_id)

            entity_details = await self.entity_services.get_by_id(entity_id)
            integration_details = await self.integration_services.get_by_id(integrationId)

            if not entity_details:
                raise ValueError(f"Entity with entity_id {entity_id} not found!")
            if not integration_details:
                raise ValueError(f"Integration with integrationId {integrationId} not found!")

            organizationId = ObjectId(integration_details["organizationId"])
          
            entity_name = entity_details["name"]

            metadata_collections = {
                "campaign": CampaignMetadata,
                "adset": AdsetMetadata,
                "ad": AdMetadata
            }

            identifier_field = {
                "campaign": "campaign_id",
                "adset": "adset_id",
                "ad": "ad_id"
            }

            metadata_collection = metadata_collections.get(entity_name)
            field_key = identifier_field.get(entity_name)

            if not metadata_collection or not field_key:
                logger.error(f"Unsupported entity type: {entity_name}")
                return
            
            # Calculate total items for progress tracking
            total_items = sum(
                len(meta_data.get('data', [])) 
                for data in insights_data 
                for meta_data in data.values()
            )
            completed_items = 0

            for data in insights_data:
                for meta_data in data.values():
                    for insight in meta_data.get('data', []):
                        identifier = insight.get(field_key)
                        date_start = insight.get('date_start')

                        if not date_start:
                            logger.error("Missing date_start in the insights data.")
                            completed_items += 1
                            if progress_callback:
                                await progress_callback(completed_items, total_items)
                            continue

                        metadata = await metadata_collection.find_one({field_key: identifier, "integrationId": integrationId})
                        if not metadata:
                            logger.error(f"Metadata not found for {field_key} {identifier}.")
                            completed_items += 1
                            if progress_callback:
                                await progress_callback(completed_items, total_items)
                            continue

                        identifierId = metadata.id
                        filter_query = {"integrationId": integrationId, "identifierId": identifierId, "insights.date_start": date_start}
                        entity_insights = await EntityInsights.find_one(filter_query)

                        update_data = {
                            "$set": {
                                "entity": entityId,
                                "integrationId": integrationId,
                                "organizationId": organizationId,
                                "platform": platform,
                                "identifierId": identifierId,
                                "insights": insight,
                                "updatedAt": datetime.now()
                            }
                        }

                        if not entity_insights:
                            update_data["$set"].update({"createdAt": datetime.now()})
                            entity_insights = EntityInsights(**update_data["$set"])
                            await entity_insights.insert()
                        else:
                            await entity_insights.update(update_data)
                        
                        # Update progress after each item
                        completed_items += 1
                        if progress_callback:
                            await progress_callback(completed_items, total_items)
        
        except Exception as e:
            logger.error("Traceback: %s", traceback.format_exc())
            raise