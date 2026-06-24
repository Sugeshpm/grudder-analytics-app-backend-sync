"""Services for videoAsset model."""

from app.database.models.meta.creatives import Creative
from app.services.common.integration_services import IntegrationServices
from app.database.models.meta.assets import Assets
from app.database.enums.assets_enums import AssetType
import httpx
import asyncio
import json
from bson import ObjectId
from typing import List, Dict
from app.config.env import META_BASE_URL, META_VERSION
from app.config.logger import custom_logger
from datetime import datetime, timezone
import traceback
from app.services.common.s3_service.s3_service_class import S3Service


logger = custom_logger()


class VideoAssetServices:
    def __init__(self):
        self.integration_services = IntegrationServices()
        self.s3_service = S3Service()

    async def get_video_ids(self, integrationId: str) -> List[str]:
        """Fetch unique video IDs associated with a given integrationId."""
        integration_id_obj = ObjectId(integrationId)
        creatives = await Creative.find({"integrationId": integration_id_obj}).to_list(None)

        video_ids = set()

        for creative in creatives:
            video_ids.update(
                video["video_id"]
                for video in (creative.asset_feed_spec or {}).get("videos", [])
                if video.get("video_id")
            )

            video_data = (creative.object_story_spec or {}).get("video_data", {})
            if video_data.get("video_id"):
                video_ids.add(video_data["video_id"])

        return list(video_ids)

    async def get_video_data(
        self,
        integrationId: str,
        access_token: str,
        video_ids: List[str]
    ) -> List[dict]:
        """Fetch video data using Facebook Batch API safely (no shared failure)."""

        try:
            base_url = f"{META_BASE_URL}/{META_VERSION}"
            max_urls_per_batch = 50  # Meta allows up to 50 calls per batch
            retries = 5
            retry_delay = 15
            timeout_duration = 360

            ad_videos = []
            total_batches = 0
            total_urls = 0

            # ✅ One video per relative_url (prevents single failure killing group)
            relative_urls = [
                {
                    "method": "GET",
                    "relative_url": f"{video_id}?fields=id,picture,source,status,title,created_time,embed_html"
                }
                for video_id in video_ids
            ]

            async with httpx.AsyncClient(timeout=timeout_duration) as client:

                for j in range(0, len(relative_urls), max_urls_per_batch):

                    batch = relative_urls[j:j + max_urls_per_batch]
                    retry_count = 0

                    while retry_count < retries:
                        try:
                            batch_payload = {
                                "access_token": access_token,
                                "batch": batch
                            }

                            response = await client.post(
                                base_url,
                                json=batch_payload
                            )

                            if response.status_code != 200:
                                logger.error(
                                    f"Non-200 status code received: {response.status_code}"
                                )
                                retry_count += 1
                                await asyncio.sleep(retry_delay)
                                continue

                            batch_responses = response.json()

                            # Global batch-level error (rare but possible)
                            if isinstance(batch_responses, dict) and batch_responses.get("error"):
                                logger.error(
                                    f"Facebook API Batch Error: "
                                    f"{batch_responses['error'].get('message')}"
                                )
                                return []

                            # Process individual responses
                            for k, batch_response in enumerate(batch_responses):

                                if batch_response.get("code") == 200:
                                    try:
                                        data = json.loads(batch_response["body"])
                                        ad_videos.append(data)
                                    except Exception as parse_error:
                                        logger.error(
                                            f"JSON parse error at batch index {j + k}: {parse_error}"
                                        )

                                else:
                                    # Individual failure — does NOT stop execution
                                    try:
                                        error_body = json.loads(
                                            batch_response.get("body", "{}")
                                        )
                                    except Exception:
                                        error_body = {}

                                    logger.error(
                                        f"Video fetch failed for index {j + k}: "
                                        f"{error_body.get('error', {})}"
                                    )

                            break  # Success → exit retry loop

                        except httpx.RequestError as e:
                            logger.error(f"Network issue: {e}")
                            retry_count += 1
                            await asyncio.sleep(retry_delay)

                        except Exception as e:
                            logger.error(f"Unexpected error: {e}")
                            return []

                    total_batches += 1
                    total_urls += len(batch)

                    # Small delay to avoid rate spike
                    await asyncio.sleep(1)

            logger.info(
                f"Video fetch completed. "
                f"Batches: {total_batches}, URLs processed: {total_urls}"
            )

            return ad_videos

        except Exception as e:
            logger.error(f"Error in fetching video data: {e}")
            return []
    async def store_video_data(self, integrationId: str, platform_id: str, ad_videos: List[Dict]) -> None:
        """Store video data in the database using creativeIds (just like image store logic)."""
        try:
            # Build the set of video IDs from ad_videos for filtering/search
            video_ids = [video.get("id") for video in ad_videos]

            filter_input = {
                "assets.id": {"$in": video_ids},
                "integrationId": ObjectId(integrationId),
                "type": AssetType.VIDEO.value,
                "platform": ObjectId(platform_id)
            }

            # Query for existing assets with those video IDs
            existing_assets = await Assets.find(filter_input).to_list()
            logger.info(f"Existing assets: {len(existing_assets)}")
            # Create a set of existing asset IDs for fast lookup
            existing_asset_ids = set()
            for asset in existing_assets:
                video_id = getattr(asset.assets, "id", None)
                if video_id:
                    existing_asset_ids.add(video_id)
            # Non-existing assets are those videos not present in DB by their "id"
            non_existing_assets = [video for video in ad_videos if video.get("id") not in existing_asset_ids]
            logger.info(f"Non-existing assets: {len(non_existing_assets)}")

            # if existing_assets:
            #     for asset in existing_assets:
            #         video_id = getattr(asset.assets, "id", None)
            #         if not video_id:
            #             logger.info(f"Video ID not found for asset: {asset}")
            #             continue

            #         #FIXME:The creatives are not mapping with the assets, we found some creatives that not included in the asset.creativeIds, but still use the same asset.
            #         updatedCreativeIds = await Creative.find({
            #             "$or": [
            #                 {"video_id": video_id},
            #                 {"asset_feed_spec.videos.video_id": video_id},
            #                 {"object_story_spec.video_data.video_id": video_id}
            #             ],
            #             "integrationId": ObjectId(integrationId)
            #         }).to_list()
            #         creative_ids = [creative.id for creative in updatedCreativeIds]

            #         # Find the complete video asset in the source ad_videos list
            #         video_asset = next((v for v in ad_videos if v.get("id") == video_id), asset.assets.dict())

            #         await asset.update({
            #             "$set": {
            #                 "creativeIds": creative_ids,
            #                 "assets": video_asset,
            #                 "updatedAt": datetime.now(timezone.utc),
            #                 "type": AssetType.VIDEO.value
            #             }
            #         })
            # else:
            #     logger.info(f"No existing assets found")

            if non_existing_assets:
                logger.info(f"Storing non-existing assets: {len(non_existing_assets)}")
                for asset in non_existing_assets:
                    video_id = asset.get("id")
                    updatedCreativeIds = await Creative.find({
                        "$or": [
                            {"video_id": video_id},
                            {"asset_feed_spec.videos.video_id": video_id},
                            {"object_story_spec.video_data.video_id": video_id}
                        ],
                        "integrationId": ObjectId(integrationId)
                    }).to_list()
                    creative_ids = [creative.id for creative in updatedCreativeIds]
                    if not creative_ids:
                        logger.info(f"No creative IDs found for video ID: {video_id}")
                        continue
                    
                    
                    
                    if not asset.get("source"):
                        logger.info(f"No source URL found for video ID: {video_id}")
                    else:
                        uploaded_file = await self.s3_service.upload_file_from_url(
                            file_url=asset.get("source"),
                            name=f"{integrationId}/videos/{video_id}.mp4"
                        )
                        asset["source"] = uploaded_file.get("url")
                    

                    new_asset = Assets(
                        creativeIds=creative_ids,
                        assets=asset,
                        createdAt=datetime.now(timezone.utc),
                        updatedAt=datetime.now(timezone.utc),
                        platform=platform_id,
                        integrationId=integrationId,
                        type=AssetType.VIDEO.value
                    )
                    
                    
                    
                    
                    await new_asset.insert()
            else:
                logger.info(f"No non-existing assets found")

        except Exception as e:
            logger.error(f"Error in storing video data: {e}")
            return False
        return True
