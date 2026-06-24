from app.utils.data_utils import DataUtils
from app.services.common.integration_services import IntegrationServices
from app.database.models.meta.assets import Assets
import httpx
from app.config.logger import custom_logger
from datetime import datetime, timezone
from app.database.enums.assets_enums import AssetType
from app.services.common.s3_service.s3_service_class import S3Service
from app.database.enums.assets_enums import AssetSource
from app.utils.phash import generate_phash_from_url

logger = custom_logger()


class SyncUtils:
    
    def __init__(self):
        self.data_utils = DataUtils()
        self.integration_services = IntegrationServices()
        self.s3_services = S3Service()
    
    
    async def get_asset_id_to_meta_ads(self, integrationId: str, platform_id: str, platform_data: dict):
        """
        Function to append asset data from meta ads collection.
        """
        #Get asset type and asset ids from ad entity.
        asset_type, video_ids, image_hashes = self.data_utils.get_asset_id_from_ad_entity(platform_data)

        instagram_media_id = self.get_instagram_media_id(platform_data) if asset_type == AssetType.VIDEO.value else None
        effective_object_story_id = self.get_effective_object_story_id(platform_data) if asset_type == AssetType.VIDEO.value else None
        ad_copy = self.get_copy_from_platform_data(platform_data) if asset_type == AssetType.VIDEO.value else None
        
        #Core asset details.............    
        video_assets = await self.get_video_asset_ids(integrationId, platform_id, video_ids, instagram_media_id, effective_object_story_id, ad_copy) if video_ids else []
        image_assets = await self.get_image_asset_ids(integrationId, platform_id, image_hashes) if image_hashes else []

        return (video_assets, asset_type, image_assets)
        
        
                
       
    async def get_video_asset_ids(self, integrationId: str, platform_id: str, video_ids: list, instagram_media_id: str, effective_object_story_id: str, ad_copy: str):
        """
        Function to get video asset ids from meta ads collection.
        """
        asset_ids = []
        for video_id in video_ids:
            
            match_query = [{"assets.id": video_id}]
            if ad_copy:
                match_query.append({"assets.caption": ad_copy})
            if instagram_media_id:
                match_query.append({"assets.effective_instagram_media_id": instagram_media_id})
            if effective_object_story_id:
                match_query.append({"assets.effective_object_story_id": effective_object_story_id})
            asset = await Assets.find_one({"integrationId": integrationId, "platform": platform_id, "$or": match_query })
            if asset:
                asset_ids.append(asset.id)
            else:
                instagram_media = await self.get_instagram_media_details_from_meta_ads(integrationId, platform_id, instagram_media_id) if instagram_media_id else None   
                logger.warning(f"⚠️ Video asset with ID {video_id} not found in assets collection for integration {integrationId}.")
                new_asset_ids = await self.create_video_assets(integrationId, platform_id, [video_id], instagram_media, effective_object_story_id)
                if new_asset_ids:
                    asset_ids.extend(new_asset_ids)
        return asset_ids
    async def create_video_assets(self, integrationId: str, platform_id: str, video_ids: list, instagram_media: dict, effective_object_story_id: str):
        """
        Function to create video assets in assets collection.
        """
        asset_ids = []
        for video_id in video_ids:
            asset_details = await self.get_video_details_from_meta_ads(integrationId, platform_id, video_id,instagram_media, effective_object_story_id)
            if not asset_details:
                logger.error(f"❌ Failed to get video details for video ID {video_id} from Graph API for integration {integrationId}. Skipping asset creation.")
                continue
            new_asset = Assets(
                        creativeIds=[],
                        assets=asset_details,
                        createdAt=datetime.now(timezone.utc),
                        updatedAt=datetime.now(timezone.utc),
                        platform=platform_id,
                        integrationId=integrationId,
                        type=AssetType.VIDEO.value
                    )
            asset = await Assets.insert_one(new_asset)
            asset_ids.append(new_asset.id)
            logger.info(f"✅ Created video asset with ID {video_id} in asset collection for integration {integrationId}.")
        return asset_ids
    async def get_video_details_from_meta_ads(self, integrationId: str, platform_id: str, video_id: str, instagram_media: dict, effective_object_story_id: str):
       #Call graph API to get video details and update meta ads collection with video title and description.
        try:
           
            params = "id,picture,source,status,title,description,created_time"
            integration_details = await self.integration_services.get_by_id(integrationId)
            access_token = integration_details["accessToken"]
            url = f"https://graph.facebook.com/v15.0/{video_id}?fields={params}&access_token={access_token}"
            async with httpx.AsyncClient() as client:
                response = await client.get(url)
            if response.status_code == 200:
                video_details = response.json()

                resp = video_details
                if video_url := video_details.get("source"):
                    custom_video = await self.s3_services.upload_file_from_url(video_url, f"{integrationId}/videos/{video_id}.mp4")
                    video_details["source"] = custom_video.get("url")
                    video_details["phash"] = generate_phash_from_url(custom_video.get("url"))
                    return video_details
                else:
                    video_url = instagram_media.get("media_url") if instagram_media else None
                    custom_video = await self.s3_services.upload_file_from_url(video_url, f"{integrationId}/videos/{video_id}.mp4") if video_url else None
                    if not instagram_media:
                        return video_details
                    video_details_ig = instagram_media.copy()
                    video_details_ig["id"] = video_id
                    video_details_ig["effective_instagram_media_id"] = instagram_media.get("id")
                    video_details_ig["effective_object_story_id"] = effective_object_story_id
                    if custom_video:
                        video_details_ig["media_url"] = custom_video.get("url")
                        video_details_ig["phash"] = generate_phash_from_url(custom_video.get("url"))
                    return video_details_ig
                                # If no instagram_media and no source, keep original video_details
            else:
                video_url = instagram_media.get("media_url") if instagram_media else None
                custom_video = await self.s3_services.upload_file_from_url(video_url, f"{integrationId}/videos/{video_id}.mp4") if video_url else None
                if not instagram_media:
                        return video_details
                unique_effective_object_story_id = self.data_utils.get_unique_effective_object_story_id(effective_object_story_id)
                video_details_ig = instagram_media.copy()
                video_details_ig["id"] = video_id
                video_details_ig["effective_instagram_media_id"] = instagram_media.get("id")
                video_details_ig["unique_effective_object_story_id"] = unique_effective_object_story_id
                video_details_ig["effective_object_story_id"] = effective_object_story_id
                if custom_video:
                    video_details_ig["media_url"] = custom_video.get("url")
                    video_details_ig["phash"] = generate_phash_from_url(custom_video.get("url"))
                    return video_details_ig
                logger.error(f"❌ Failed to fetch video details for video ID {video_id} from Graph API for integration {integrationId}. Status code: {response.status_code}, Response: {response.text}")
                return None
        except Exception as e:
            logger.error(f"❌ Error fetching video details for video ID {video_id} from Graph API for integration {integrationId}: {e}")
            return None
        
    async def get_image_asset_ids(self, integrationId: str, platform_id: str, image_hashes: list):
        """
        Function to get image asset ids from meta ads collection.
        """
        asset_ids = []
        for image_hash in image_hashes:
            asset = await Assets.find_one({"integrationId": integrationId, "platform": platform_id, "assets.hash": image_hash})
            if asset:
                asset_ids.append(asset.id)
            else:
                logger.warning(f"⚠️ Image asset with hash {image_hash} not found in assets collection for integration {integrationId}.")
                new_asset_ids = await self.create_image_assets(integrationId, platform_id, [image_hash])
                if new_asset_ids:
                    asset_ids.extend(new_asset_ids)
        return asset_ids
    async def create_image_assets(self, integrationId: str, platform_id: str, image_hashes: list):
        """
        Function to create image assets in assets collection.
        """
        asset_ids = []
        for image_hash in image_hashes:
            asset_details = await self.get_image_details_from_meta_ads(integrationId, platform_id, image_hash)
            if not asset_details:
                logger.error(f"❌ Failed to get image details for image hash {image_hash} from Graph API for integration {integrationId}. Skipping asset creation.")
                continue
            new_asset = Assets(
                        creativeIds=[],
                        assets=asset_details,
                        createdAt=datetime.now(timezone.utc),
                        updatedAt=datetime.now(timezone.utc),
                        platform=platform_id,
                        integrationId=integrationId,
                        type=AssetType.IMAGE.value
                    )
            asset = await Assets.insert_one(new_asset)
            asset_ids.append(new_asset.id)
            logger.info(f"✅ Created image asset with hash {image_hash} in asset collection for integration {integrationId}.")
        return asset_ids
    async def get_image_details_from_meta_ads(self, integrationId: str, platform_id: str, image_hash: str):
       #Call graph API to get image details and update meta ads collection with image details.
        try:
            params = "id,name,hash,permalink_url,created_time,status"
            integration_details = await self.integration_services.get_by_id(integrationId)
            access_token = integration_details["accessToken"]
            account_id = integration_details["accountId"]
            url = f"https://graph.facebook.com/v15.0/act_{account_id}/adimages?fields={params}&limit=50&hashes=['{image_hash}']&access_token={access_token}"
            async with httpx.AsyncClient() as client:
                response = await client.get(url)
            if response.status_code == 200:
                images = response.json().get("data", [])
                for image in images:
                    if image.get("hash") == image_hash:
                        custom_image = await self.s3_services.upload_file_from_url(image.get("permalink_url"), f"{integrationId}/images/{image_hash}.jpg")
                        image["permalink_url"] = custom_image.get("url")
                        image["phash"] = generate_phash_from_url(custom_image.get("url"))
                        return image
                logger.warning(f"⚠️ Image with hash {image_hash} not found in Graph API response for integration {integrationId}.")
            else:
                logger.error(f"❌ Failed to fetch image details for image hash {image_hash} from Graph API for integration {integrationId}. Status code: {response.status_code}, Response: {response.text}")
            return None
        except Exception as e:
            logger.error(f"❌ Error fetching image details for image hash {image_hash} from Graph API for integration {integrationId}: {e}")
            return None
    
    async def get_instagram_media_details_from_meta_ads(self, integrationId: str, platform_id: str, instagram_media_id: str):
         #Call graph API to get instagram media details and update meta ads collection with media details.
        try:
            params = "media_url,video_title,shortcode,id,timestamp,caption,media_product_type,media_type,permalink,username,thumbnail_url"
            integration_details = await self.integration_services.get_by_id(integrationId)
            access_token = integration_details["accessToken"]
            url = f"https://graph.facebook.com/v15.0/{instagram_media_id}?fields={params}&access_token={access_token}"
            async with httpx.AsyncClient() as client:
             response = await client.get(url)
            if response.status_code == 200:
                data = response.json()
                if data.get("media_type") == "VIDEO" and data.get("thumbnail_url"):
                    custom_thumbnail_url = await self.store_thumbnail_url_in_s3_and_get_custom_url(data.get("thumbnail_url"), integrationId, instagram_media_id)
                    data["thumbnail_url"] = custom_thumbnail_url
                return data
            else:
                logger.error(f"❌ Failed to fetch Instagram media details for media ID {instagram_media_id} from Graph API for integration {integrationId}. Status code: {response.status_code}, Response: {response.text}")
            return None
        except Exception as e:
              logger.error(f"❌ Error fetching Instagram media details for media ID {instagram_media_id} from Graph API for integration {integrationId}: {e}")
              return None
          
    async def store_thumbnail_url_in_s3_and_get_custom_url(self, thumbnail_url: str, integrationId: str, media_id: str):
        """
        Utility function to store thumbnail in S3 and get custom URL.
        """
        try:
            custom_thumbnail = await self.s3_services.upload_file_from_url(thumbnail_url, f"{integrationId}/thumbnails/{media_id}.jpg")
            return custom_thumbnail.get("url")
        except Exception as e:
            logger.error(f"❌ Error uploading thumbnail for media ID {media_id} to S3 for integration {integrationId}: {e}")
            return None
    def get_instagram_media_id(self, platform_data: dict):
        return (
            platform_data.get("adcreatives", {})
            .get("data", [{}])[0]
            .get("effective_instagram_media_id")
        )
        
    def get_effective_object_story_id(self, platform_data: dict):
        return (
            platform_data.get("adcreatives", {})
            .get("data", [{}])[0]
            .get("effective_object_story_id")
        )
    
    def get_copy_from_platform_data(self, platform_data: dict):
        
        copy_from_ofs = (
             platform_data.get("adcreatives", {})
            .get("data", [{}])[0]
            .get("bodies", [{}])[0].get("text")
        )
        
        copy_from_afs = (
            platform_data.get("adcreatives", {})
            .get("data", [{}])[0]
            .get("bodies", [{}])[0].get("text")
        )
        if copy_from_ofs:
            return copy_from_ofs
        elif copy_from_afs:
            return copy_from_afs
        else:
            return None
        
    async def update_sync_progress(self, integration_id: str, level: str, step: str, completed: int, total: int):
        """
        Update sync progress for a specific entity level and step.
        
        Args:
            integration_id: The integration ID
            level: Entity level (campaign, adset, ad, adgroup)
            step: Current step (fetch_info, store_info, fetch_insight, store_insight)
            completed: Number of completed items
            total: Total number of items to process
        """
        try:
            await self.integration_services.update(
                integration_id,
                {
                    "syncProgress": {
                        "level": level,
                        "step": step,
                        "total": total,
                        "completed": completed
                    }
                }
            )
            logger.info(f"📊 Sync progress updated - Level: {level}, Step: {step}, Progress: {completed}/{total}")
        except Exception as e:
            logger.error(f"❌ Error updating sync progress: {e}")
    
    async def reset_sync_progress(self, integration_id: str):
        """
        Reset sync progress after sync completes.
        
        Args:
            integration_id: The integration ID
        """
        try:
            await self.integration_services.update(
                integration_id,
                {
                    "syncProgress": None
                }
            )
            logger.info(f"🔄 Sync progress reset for integration {integration_id}")
        except Exception as e:
            logger.error(f"❌ Error resetting sync progress: {e}")
            
    async def extend_thumbnail_url_with_s3_url(self, platform_data: dict, integrationId: str):
        # sourcery skip: use-named-expression
        """
        Extend thumbnail URL with S3 URL if thumbnail URL is present in platform data.
        """
        thumbnail_url = (
            platform_data.get("adcreatives", {})
            .get("data", [{}])[0]
            .get("thumbnail_url")
        )
        if thumbnail_url:
            custom_thumbnail_url = await self.store_thumbnail_url_in_s3_and_get_custom_url(thumbnail_url, integrationId, "thumbnail")
            platform_data["adcreatives"]["data"][0]["thumbnail_url"] = custom_thumbnail_url
        return platform_data