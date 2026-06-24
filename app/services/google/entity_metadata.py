
"""This module contains the functions to get entity metadata from Google Ads API"""

import httpx
from app.services.common.integration_services import IntegrationServices
from app.services.common.entity_services import EntityServices
from app.config.env import DEVELOPER_TOKEN, GOOGLE_VERSION
from app.services.common.entity_field_services import EntityFieldServices
from app.database.models.google.entity_metadata import GoogleCampaignMetadata, GoogleAdgroupMetadata
from app.config.logger import custom_logger
from datetime import datetime
from bson import ObjectId
import traceback

logger = custom_logger()

class EntityMetadataServices:
    def __init__(self):
        self.integration_services = IntegrationServices()
        self.entity_services = EntityServices()
        self.entity_field_services = EntityFieldServices()

    async def get_entity_metadata(self, integrationId, entity_id, platform_id, access_token):
        try:
            entity_details = await self.entity_services.get_by_id(entity_id)
            integration_details = await self.integration_services.get_by_id(integrationId)   

            customer_id = integration_details["accountId"]
            manager_id = integration_details["manager_id"]
            developer_token = DEVELOPER_TOKEN
        
            entity_fields = await self.entity_field_services.get_all({"entity": entity_id, "platform": platform_id})

            if not entity_fields or not isinstance(entity_fields, list) or not entity_fields[0]:
                return {"error": "Invalid or empty fields data"}

            field_names = [field["name"] for field in entity_fields[0]["fields"]]
            table = entity_fields[0]["table"]

            query = f"SELECT {', '.join([f'{table}.{field}' for field in field_names])} FROM {table}"

            url = f'https://googleads.googleapis.com/{GOOGLE_VERSION}/customers/{customer_id}/googleAds:searchStream'
            body = {"query": query}
            headers = {
                'Authorization': f'Bearer {access_token}',
                'developer-token': developer_token,
                'login-customer-id': manager_id,
                'Content-Type': 'application/json',
            }

            async with httpx.AsyncClient(timeout=300) as client:
                response = await client.post(url, json=body, headers=headers)
                response.raise_for_status()
                
                data = response.json()
                entity_metadata = [item['results'] for item in data if 'results' in item]
                
                return {"data": entity_metadata}

        except httpx.HTTPStatusError as e:
            error_body = e.response.text if e.response else "No response content"
            return {"error": f"Request failed with status code {e.response.status_code}: {error_body}"}

        except httpx.RequestError as e:
            return {"error": f"Request failed due to connection error: {e}"}
        
        except Exception as e:
            return {"error": f"Unexpected error: {e}"}
        

    async def store_entity_metadata(self, integrationId, entity_id, platform_id, entity_metadata, progress_callback=None):
        try:
            integrationId = ObjectId(integrationId)
            platform = ObjectId(platform_id)
            current_date = datetime.now()

            entity_details = await self.entity_services.get_by_id(entity_id)
            integration_details = await self.integration_services.get_by_id(integrationId)

            organizationId = ObjectId(integration_details["organizationId"])
            entity_name = entity_details["name"]
            entityId = ObjectId(entity_details["id"])

            inserted_count = 0
            updated_count = 0
            
            # Calculate total items for progress tracking
            total_items = sum(len(list_items) for list_items in entity_metadata.get("data", []))
            completed_items = 0

            if entity_name == "campaign":
                for list in entity_metadata.get("data", []):  
                    for entry in list:  
                        campaign = entry.get("campaign")  

                        entity_data = {
                            "campaign_id": campaign.get("id"),
                            "name": campaign.get("name"),
                            "platform_data": {
                                "status": campaign.get("status"),
                                "created_time": campaign.get("startDate"),
                                "advertising_channel_type": campaign.get("advertisingChannelType"),
                            },
                            "platform": platform,
                            "integrationId": integrationId,
                            "organizationId": organizationId,
                            "entity": entityId,
                            "updatedAt": current_date,
                        }

                        filter_query = {
                            "campaign_id": entity_data["campaign_id"],
                            "integrationId": integrationId,
                        }

                        update_data = {
                            "$set": entity_data,
                            "$setOnInsert": {
                                "createdAt": current_date,
                            }
                        }

                        result = await GoogleCampaignMetadata.find_one(filter_query).update(update_data, upsert=True)
                        
                        # Update progress
                        completed_items += 1
                        if progress_callback:
                            await progress_callback(completed_items, total_items)
            
            elif entity_name == "adgroup":
                for list in entity_metadata.get("data", []):  
                    for entry in list:  
                        adgroup = entry.get("adGroup") 

                        campaign_id = adgroup.get("campaign", "").split("/")[-1]

                        campaignId = await GoogleCampaignMetadata.find_one({"campaign_id": campaign_id, "integrationId": integrationId})
                        # if not campaignId:
                        #     logger.warning(f"Campaign with ID {campaign_id} not found for integrationId {integrationId}.")
                        #     continue

                        entity_data = {
                            "adgroup_id": adgroup.get("id"),
                            "name": adgroup.get("name"),
                            "platform_data": {
                                "status": adgroup.get("status"),
                                "type": adgroup.get("type"),
                            },
                            "platform": platform,
                            "integrationId": integrationId,
                            "campaignId": campaignId.id,
                            "organizationId": organizationId,
                            
                            "entity": entityId,
                            "updatedAt": current_date,
                        }

                        filter_query = {
                            "adgroup_id": entity_data["adgroup_id"],
                            "integrationId": integrationId,
                        }

                        update_data = {
                            "$set": entity_data,
                            "$setOnInsert": {
                                "createdAt": current_date,
                            }
                        }

                        result = await GoogleAdgroupMetadata.find_one(filter_query).update(update_data, upsert=True)
                        
                        # Update progress
                        completed_items += 1
                        if progress_callback:
                            await progress_callback(completed_items, total_items)
               
                # logger.info(f"Stored campaign metadata: {inserted_count} inserted, {updated_count} updated.")

            else:
                logger.warning(f"Entity type '{entity_name}' is not supported for metadata storage.")
                return {"error": f"Unsupported entity type: {entity_name}"}

        except Exception as e:
            logger.error(f"An error occurred while storing entity metadata: {e}")
            logger.debug(traceback.format_exc())
            return {"error": f"An error occurred: {str(e)}"}
