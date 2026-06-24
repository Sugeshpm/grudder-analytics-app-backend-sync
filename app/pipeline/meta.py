
""" This module contains the MetaServices class which is responsible for processing integrations and entities."""

from datetime import datetime, timezone
import asyncio
from app.config.logger import custom_logger
from app.services.meta.entity_metadata import EntityMetadataServices
from app.services.meta.entity_insights import EntityInsightServices
from app.services.meta.assets.image import ImageServices
from app.services.common.integration_services import IntegrationServices
from app.services.meta.assets.video import VideoAssetServices
from app.services.meta.assets.carousel import CarouselAssetServices
from app.services.meta.creatives import CreativeServices
from app.services.common.entity_services import EntityServices
from app.services.meta.identities import IdentityServices
from app.services.common.sync_logs import SyncLogServices
from app.utils.sync_utils import SyncUtils
from bson import ObjectId


logger = custom_logger()


class MetaServices:
    def __init__(self):
        self.entity_metadata_services = EntityMetadataServices()
        self.entity_insight_services = EntityInsightServices()
        self.image_services = ImageServices()
        self.integration_services = IntegrationServices()
        self.video_asset_services = VideoAssetServices()
        self.carousel_asset_services = CarouselAssetServices()
        self.creative_services = CreativeServices()
        self.entity_services = EntityServices()
        self.identity_services = IdentityServices()
        self.sync_log_services = SyncLogServices()
        self.sync_utils = SyncUtils()

    async def process_integrations(self, integrationId: str):
        """
        Function to process integrations by looping through all entities and fetching their details.
        """
        try:
            logger.info(f"🔄 Sync process started for integrationId {integrationId}, status set to PENDING.")

            last_sync_date = await self.sync_log_services.get_all({"integrationId": integrationId})
            integration_details = await self.integration_services.get_by_id(integrationId)
            access_token = integration_details["accessToken"]
            platform_id = integration_details["platform"]
            onboarded_date = (integration_details.get("syncStartDate").strftime("%Y-%m-%d") if integration_details.get("syncStartDate") else None)    

            current_time = datetime.now(timezone.utc).strftime('%Y-%m-%d')
            entities = await self.entity_services.get_all({"platformId": platform_id})
            
            # Track progress for each entity level
            entity_progress = {}
            for entity in entities:
                entity_details = await self.entity_services.get_by_id(entity.get('_id'))
                entity_name = entity_details["name"]
                entity_progress[entity_name] = {"current": 0, "total": 0}

            for entity in entities:
                try:
                    entity_id = entity.get('_id')
                    if not entity_id:
                        raise ValueError("Entity ID is missing.")

                    entity_details = await self.entity_services.get_by_id(entity_id)
                    entity_name = entity_details["name"]
                    
                    # Find last sync date for the current entity
                    entity_sync_data = next(
                        (log for sync_data in last_sync_date for log in sync_data["logs"] if log["entity_name"] == entity_name),
                        None,
                    )
                    last_sync_at = entity_sync_data["last_sync_at"] if entity_sync_data else None
                    last_sync_date_for_entity = (
                        last_sync_at.strftime("%Y-%m-%d") if last_sync_at and isinstance(last_sync_at, datetime) else None
                    )

                    # Fetch active identities
                    active_identities_id = await self.identity_services.get_active_identities(entity_id, integrationId, access_token, onboarded_date, current_time, start_date=None, end_date= None, last_sync_date=last_sync_date_for_entity)
                    logger.info(f"🔍 Active Identities fetched for entity {entity_name} in integration {integrationId}")
                    
                    # Set total count for progress tracking
                    total_count = len(active_identities_id)
                    entity_progress[entity_name]["total"] = total_count

                    # Step 1: Fetch entity info
                    await self.sync_utils.update_sync_progress(
                        integrationId, entity_name, "fetch_info", 0, total_count
                    )
                    entity_info = await self.entity_metadata_services.get_entity_info(entity_id, platform_id, integrationId, access_token, active_identities_id)
                    logger.info(f"📝 {entity_name} Entity Info fetched for integration {integrationId}")
                    await self.sync_utils.update_sync_progress(
                        integrationId, entity_name, "fetch_info", total_count, total_count
                    )
                
                    # Step 2: Store entity info
                    async def store_info_progress(completed, total):
                        await self.sync_utils.update_sync_progress(
                            integrationId, entity_name, "store_info", completed, total
                        )
                    
                    await self.entity_metadata_services.store_entity_info(
                        integrationId, entity_id, platform_id, entity_info, 
                        progress_callback=store_info_progress
                    )
                    logger.info(f"💾 {entity_name} Entity Info stored for integration {integrationId}")
                    

                    # Fetch and store insights data
                    
                    #Skip fetching insights for adset level 
                    # if entity_name in [ "adset"]:
                    #     logger.info(f"⚠️ Skipping insights fetch for entity {entity_name} in integration {integrationId} as it's currently not required.")
                    #     continue
                  
                    # Step 3: Fetch entity insights
                    await self.sync_utils.update_sync_progress(
                        integrationId, entity_name, "fetch_insight", 0, total_count
                    )
                    insights_data = await self.entity_insight_services.get_entity_insights(entity_id, platform_id, integrationId, access_token, active_identities_id, onboarded_date, current_time, start_date=None, end_date=None, last_sync_date=last_sync_date_for_entity)                    
                    
                    logger.info(f"📊 {entity_name} Entity Insights fetched for integration {integrationId}")
                    await self.sync_utils.update_sync_progress(
                        integrationId, entity_name, "fetch_insight", total_count, total_count
                    )

                    # Step 4: Store entity insights
                    async def store_insight_progress(completed, total):
                        await self.sync_utils.update_sync_progress(
                            integrationId, entity_name, "store_insight", completed, total
                        )
                    
                    await self.entity_insight_services.store_entity_insights(
                        integrationId, entity_id, platform_id, insights_data,
                        progress_callback=store_insight_progress
                    )

                    logger.info(f"💾 {entity_name} Entity Insights stored for integration {integrationId}")

                    #FIXME:store asset in ad level and remove creative
                    # if entity_name == "ad":
                        # Fetch and store creative data
                        # creative_data = await self.creative_services.get_creative_data(integrationId, access_token, active_identities_id)
                        # logger.info(f"🎨 Creative data fetched for integration {integrationId}"
                        #             )
                        # await self.creative_services.store_creative_data(integrationId, platform_id, creative_data)
                        # logger.info(f"🖌️ Creative data stored for integration {integrationId}")

                    await self.sync_log_services.update(integrationId, entity_id, platform_id, success=True)
                    logger.info(f"🔄 Last sync updated for entity {entity_name} in integration {integrationId}")

                except Exception as e:
                    # Log the error, mark the integration as failed, and exit
                    logger.error(f"❌ Error processing entity {entity_name} for integration {integrationId}: {e}")
                    raise

            #Fetch and store image data
            # try:
            #     image_hash = await self.image_services.get_image_hash(integrationId)
            #     print(f"Number of unique image hashes: {len(image_hash)}")
            #     ad_images = await self.image_services.get_image_data(integrationId, access_token, image_hash)
            #     logger.info(f"🖼️ Image data fetched for integration {integrationId}")
            #     await self.image_services.store_image_data(integrationId, platform_id, ad_images)
            #     logger.info(f"💾 Image data stored for integration {integrationId}")
            # except Exception as e:
            #     logger.error(f"❌ Error processing image data for integration {integrationId}: {e}")
            #     raise

            # # #Fetch and store video data
            # try:
            #     video_ids = await self.video_asset_services.get_video_ids(integrationId)
            #     ad_videos = await self.video_asset_services.get_video_data(integrationId, access_token, video_ids)
            #     logger.info(f"📹 Video data fetched for integration {integrationId}")
            #     await self.video_asset_services.store_video_data(integrationId, platform_id, ad_videos)
            #     logger.info(f"💾 Video data stored for integration {integrationId}")
            # except Exception as e:
            #     logger.error(f"❌ Error processing video data for integration {integrationId}: {e}")
            #     raise

            # # Fetch and store carousel data
            # try:
            #     carousel_image_hash = await self.carousel_asset_services.get_carousel_image_hash(integrationId)
            #     ad_carousel = await self.carousel_asset_services.get_carousel_data(integrationId, access_token, carousel_image_hash)
            #     logger.info(f"🎠 Carousel data fetched for integration {integrationId}")
            #     await self.carousel_asset_services.store_carousel_data(integrationId, platform_id, ad_carousel)
            #     logger.info(f"💾 Carousel data stored for integration {integrationId}")
            # except Exception as e:
            #     logger.error(f"❌ Error processing carousel data for integration {integrationId}: {e}")
            #     raise

            # Set syncStatus to SUCCESS
            await self.integration_services.update(integrationId, {"syncStatus": "SUCCESS", "lastSyncAt": datetime.now(timezone.utc)})
            
            # Reset sync progress after successful completion
            await self.sync_utils.reset_sync_progress(integrationId)
            
            logger.info(f"✅ Integration processing complete for integrationId {integrationId}, status set to SUCCESS.")

        except Exception as e:

            await self.integration_services.update(integrationId, {"syncStatus": "FAILED", "lastSyncAt": datetime.now(timezone.utc)})
            
            # Reset sync progress after failure
            await self.sync_utils.reset_sync_progress(integrationId)
            
            logger.error(f"❌ Error in process_integrations function for integrationId {integrationId}: {e}")
            raise

    
    async def process_all_integrations(self):
        """
        Function to process all integrations by looping through all integrations and fetching their details.
        """
        try:
            integrations = await self.integration_services.get_all({"platform": "673212acdfd4e25082adba04", "status":"true"})

            await asyncio.gather(*[self.process_integrations(integration["id"]) for integration in integrations])
            logger.info("🔄 Sync process completed for all integrations.")

        except Exception as e:
            logger.error(f"❌ Error in process_all_integrations function: {e}")
            raise
                


                


