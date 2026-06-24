"""
This module contains the functions to process Google integrations."""   

from datetime import datetime, timezone
import asyncio
from app.config.logger import custom_logger
from app.services.common.integration_services import IntegrationServices
from app.services.google.entity_metadata import EntityMetadataServices
from app.services.google.entity_insights import EntityInsightsServices
from app.utils.access_token import AccessTokenServices
from app.services.common.entity_services import EntityServices
from app.services.common.sync_logs import SyncLogServices
from app.utils.sync_utils import SyncUtils
from bson import ObjectId

logger = custom_logger()

class GoogleServices:
    def __init__(self):
        self.integration_services = IntegrationServices()
        self.entity_metadata_services = EntityMetadataServices()
        self.entity_insights_services = EntityInsightsServices()
        self.entity_services = EntityServices()
        self.sync_logs = SyncLogServices()
        self.access_token_services = AccessTokenServices()
        self.sync_log_services = SyncLogServices()
        self.sync_utils = SyncUtils()  

    async def google_process_integrations(self, integrationId: str):
        """
        Function to process integrations by looping through all entities and fetching their details.
        """
        try:
            last_sync_date = await self.sync_logs.get_all({"integrationId": integrationId})
            integration_details = await self.integration_services.get_by_id(integrationId)
            access_token = await self.access_token_services.get_access_token(integrationId)
            platform_id = integration_details["platform"]
            onboarded_date = (integration_details.get("syncStartDate").strftime("%Y-%m-%d") if integration_details.get("syncStartDate") else None)
            current_date = datetime.now(timezone.utc).strftime('%Y-%m-%d')
            entities = await self.entity_services.get_all({"platformId": platform_id})  
            
            # Track progress for each entity level
            entity_progress = {}
            for entity in entities:
                entity_details = await self.entity_services.get_by_id(entity.get('_id'))
                entity_name = entity_details.get("name", "Unknown Entity")
                entity_progress[entity_name] = {"current": 0, "total": 0}

            for entity in entities:
                try:
                    entity_id = entity.get('_id')
                    if not entity_id:
                        raise ValueError("Entity ID is missing.")
                    
                    entity_details = await self.entity_services.get_by_id(entity_id)
                    entity_name = entity_details.get("name", "Unknown Entity")

                    entity_sync_data = next(
                        (log for sync_data in last_sync_date for log in sync_data["logs"] if log["entity_name"] == entity_name),
                        None,
                    )
                    last_sync_at = entity_sync_data["last_sync_at"] if entity_sync_data else None
                    last_sync_date_for_entity = (
                        last_sync_at.strftime("%Y-%m-%d") if last_sync_at and isinstance(last_sync_at, datetime) else None
                    )

                    # Step 1: Fetch entity metadata
                    logger.info(f"🔍 Fetching metadata for entity {entity_name} (ID: {entity_id})... 🕵️‍♂️")
                    await self.sync_utils.update_sync_progress(
                        integrationId, entity_name, "fetch_metadata", 0, 1
                    )
                    entity_metadata = await self.entity_metadata_services.get_entity_metadata(
                        integrationId, entity_id, platform_id, access_token
                    )                    
                    logger.info(f"✅ Metadata fetched for entity {entity_name}.")
                    
                    # Set total count based on metadata fetched
                    metadata_count = len(entity_metadata.get("data", []))
                    entity_progress[entity_name]["total"] = metadata_count
                    await self.sync_utils.update_sync_progress(
                        integrationId, entity_name, "fetch_metadata", metadata_count, metadata_count
                    )

                    # Step 2: Store entity metadata
                    logger.info(f"💾 Storing metadata for entity {entity_name}...")
                    async def store_metadata_progress(completed, total):
                        await self.sync_utils.update_sync_progress(
                            integrationId, entity_name, "store_metadata", completed, total
                        )
                    
                    await self.entity_metadata_services.store_entity_metadata(
                        integrationId, entity_id, platform_id, entity_metadata,
                        progress_callback=store_metadata_progress
                    )
                    logger.info(f"✔️ Metadata stored for entity {entity_name}.")

                    # Step 3: Fetch insights data
                    logger.info(f"🔍 Fetching insights for entity {entity_name}...")
                    await self.sync_utils.update_sync_progress(
                        integrationId, entity_name, "fetch_insight", 0, metadata_count
                    )
                    insights_data = await self.entity_insights_services.get_entity_insights(
                        integrationId, entity_id, platform_id, onboarded_date, current_date, access_token, 
                        last_sync_date=last_sync_date_for_entity
                    )
                    logger.info(f"✅ Insights fetched for entity {entity_name}.")
                    await self.sync_utils.update_sync_progress(
                        integrationId, entity_name, "fetch_insight", metadata_count, metadata_count
                    )

                    # Step 4: Store insights data
                    logger.info(f"💾 Storing insights for entity {entity_name}...")
                    async def store_insight_progress(completed, total):
                        await self.sync_utils.update_sync_progress(
                            integrationId, entity_name, "store_insight", completed, total
                        )
                    
                    await self.entity_insights_services.store_entity_insights(
                        integrationId, entity_id, platform_id, insights_data,
                        progress_callback=store_insight_progress
                    )
                    logger.info(f"✔️ Insights stored for entity {entity_name}.")
                    
                    # Update progress - mark as complete for this entity level
                    entity_progress[entity_name]["current"] = entity_progress[entity_name]["total"]
                    await self.sync_utils.update_sync_progress(
                        integrationId, entity_name, "store_insight", metadata_count, metadata_count
                    )

                    await self.sync_log_services.update(integrationId, entity_id, platform_id, success=True)
                    logger.info(f"🔄 Last sync updated for entity {entity_name} in integration {integrationId} ✅")

                except Exception as e:
                    # Log the error, mark the integration as failed, and exit
                    logger.error(f"❌ Error processing entity {entity_name} for integration {integrationId}: {e} ⚠️")
                    raise
            
            # Reset sync progress after successful completion
            await self.sync_utils.reset_sync_progress(integrationId)
            
            logger.info(f"🎉 Integration processing complete for integrationId {integrationId} 🎯 Status set to SUCCESS ✔️")

        except Exception as e:
            await self.integration_services.update(integrationId, {"syncStatus": "FAILED", "lastSyncAt": datetime.now(timezone.utc)})
            
            # Reset sync progress after failure
            await self.sync_utils.reset_sync_progress(integrationId)
            
            logger.error(f"⚡ Error in process_integrations function for integrationId {integrationId}: {e} 🚨")
            raise
        
    async def process_all_google_integrations(self):
        """
        Function to process all integrations by looping through all integrations and fetching their details.
        """
        try:

            
            print("🔄 Sync process started for all integrations.")
            integrations = await self.integration_services.get_all({"platform": "673212acdfd4e25082adba05", "status":True})


            await asyncio.gather(*[self.google_process_integrations(integration["id"]) for integration in integrations])
            logger.info("🔄 Sync process completed for all integrations.")

        except Exception as e:
            logger.error(f"❌ Error in process_all_integrations function: {e}")
            raise
                
