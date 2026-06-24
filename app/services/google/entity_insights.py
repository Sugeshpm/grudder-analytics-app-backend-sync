"""This module contains the functions to fetch entity insights from Google Ads API."""

import httpx
from datetime import datetime
from app.services.common.integration_services import IntegrationServices
from app.services.common.entity_services import EntityServices
from app.config.env import DEVELOPER_TOKEN, GOOGLE_VERSION
from app.services.common.entity_insight_fields import InsightFieldServices
from app.services.common.sync_logs import SyncLogServices
from app.database.models.common.entity import Entity
from app.database.models.google.insights import GoogleEntityInsights
from app.database.models.google.entity_metadata import GoogleCampaignMetadata, GoogleAdgroupMetadata
from datetime import timedelta
from bson import ObjectId
from app.config.logger import custom_logger
import traceback

logger = custom_logger()

class EntityInsightsServices:
    def __init__(self):
        self.integration_services = IntegrationServices()
        self.entity_services = EntityServices()
        self.entity_insights_fields = InsightFieldServices()
        self.sync_logs = SyncLogServices()


    async def get_entity_insights(
        self, integrationId, entity_id, platform_id, onboarded_date, 
         current_date, access_token, last_sync_date=None
    ):
        try:
            #print the incoming parameters
            entity_details = await self.entity_services.get_by_id(entity_id)
            integration_details = await self.integration_services.get_by_id(integrationId)
            name = entity_details["name"]

            field_data = await self.entity_insights_fields.get_all({"platform": platform_id, "entity": entity_id})
            fields = ",".join([field["Field"] for field in field_data if field["isActive"]]) or "id,name"

           
            
            # table mapping with the name of the entity
            table_mapping = {
                "campaign": "campaign",
                "adgroup": "ad_group",
                "ad": "ad",
                "keyword": "keyword",
            }
            

            customer_id = integration_details["accountId"]
            manager_id = integration_details["manager_id"]
            developer_token = DEVELOPER_TOKEN

            if last_sync_date and current_date:
                last_sync_date_dt = datetime.strptime(last_sync_date, '%Y-%m-%d')
                last24h = (last_sync_date_dt - timedelta(days=1)).strftime('%Y-%m-%d')
                time_range = f" '{last24h}' AND '{current_date}'"
            elif onboarded_date:
                time_range = f" '{onboarded_date}' AND '{current_date}'"
            # elif start_date and end_date:
            #     time_range = f" '{start_date}' AND '{end_date}'"
            else:   
                raise ValueError("Invalid date range provided)")
            
                
            query = f"SELECT {fields} FROM {table_mapping[name]} WHERE segments.date BETWEEN {time_range}"

         

            url = f'https://googleads.googleapis.com/{GOOGLE_VERSION}/customers/{customer_id}/googleAds:searchStream'
            headers = {
                'Authorization': f'Bearer {access_token}',
                'developer-token': developer_token,
                'login-customer-id': manager_id,
                'Content-Type': 'application/json',
            }

            async with httpx.AsyncClient(timeout=300) as client:
                response = await client.post(url, json={"query": query}, headers=headers)
                response.raise_for_status()
                
                data = response.json()
                insights_data = [item['results'] for item in data]
               
                return insights_data

        except httpx.RequestError as e:
            raise ValueError(f"Request error: {e}")
        except Exception as e:
            raise ValueError(f"Error: {e}")
        
    async def store_entity_insights(self, integrationId, entity_id, platform_id, insights_data, progress_callback=None):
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

            entity_name = entity_details["name"]
            organizationId = ObjectId(integration_details["organizationId"])
            
            # Calculate total items for progress tracking
            total_items = sum(len(result) for result in insights_data)
            completed_items = 0

            for result in insights_data:
                for record in result:
                    try:
                        updated_at = datetime.utcnow()

                        # Handle entity-specific logic
                        if entity_name == "campaign":
                            record_data = record.get("campaign", {})
                            entity_unique_id = record_data.get("id")
                            query = {"integrationId": integrationId, "campaign_id": entity_unique_id}
                            entity_document = await GoogleCampaignMetadata.find_one(query)

                        elif entity_name == "adgroup":
                            record_data = record.get("adGroup", {})
                            entity_unique_id = record_data.get("id")
                            query = {"integrationId": integrationId, "adgroup_id": entity_unique_id}
                            entity_document = await GoogleAdgroupMetadata.find_one(query)

                        # elif entity_name == "ad":
                        #     record_data = record.get("ad", {})
                        #     entity_unique_id = record_data.get("id")
                        #     query = {"integrationId": integrationId, "ad_id": entity_unique_id}
                        #     entity_document = await GoogleAdMetadata.find_one(query)

                        else:
                            print(f"Unsupported entity name: {entity_name}")
                            continue

                        if entity_document:
                            identifierId = entity_document.id
                        else:
                            print(f"{entity_name.title()} document not found for ID: {entity_unique_id}")
                            continue

                        insights = {
                            **record_data,
                            **record.get("metrics", {}),
                            **record.get("segments", {}),
                        }

                        date = insights.get("date")

                        for key, value in insights.items():
                            if isinstance(value, str) and value.replace(".", "", 1).isdigit():
                                insights[key] = float(value) if "." in value else int(value)

                        if "costMicros" in insights:
                            insights["costMicros"] = float(insights["costMicros"]) / 1000000

                        if "averageCpc" in insights:
                            insights["averageCpc"] = float(insights["averageCpc"]) / 1000000

                        filter_query = {
                            "integrationId": integrationId,
                            "identifierId": identifierId,
                            "insights.date": date
                        }

                        existing_document = await GoogleEntityInsights.find_one(filter_query)

                        if existing_document:
                            update_data = {
                                "$set": {
                                    "updatedAt": updated_at,
                                    "insights": insights,
                                }
                            }
                        else:
                            insight_data = {
                                "entity": entityId,
                                "identifierId": identifierId,
                                "organizationId": organizationId,
                                "platform": platform,
                                "createdAt": datetime.utcnow(),
                                "updatedAt": datetime.utcnow(),
                                "insights": insights,
                                "integrationId": integrationId
                            }
                            update_data = {"$set": insight_data}

                        await GoogleEntityInsights.find_one(filter_query).update(update_data, upsert=True)
                        
                        # Update progress
                        completed_items += 1
                        if progress_callback:
                            await progress_callback(completed_items, total_items)

                    except Exception as e:
                        print(f"Error: Failed to process insight data - {e}")
                        print(traceback.format_exc())
                        # Update progress even on error
                        completed_items += 1
                        if progress_callback:
                            await progress_callback(completed_items, total_items)
        except Exception as e:
            logger.error(f"Error in storing entity insights: {e}")
            logger.debug(traceback.format_exc())
            raise ValueError(f"Error in storing entity insights: {e}")
