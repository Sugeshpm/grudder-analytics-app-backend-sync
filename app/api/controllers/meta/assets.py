

from app.services.meta.assets.image import ImageServices
from app.services.meta.assets.video import VideoAssetServices
from app.services.meta.assets.carousel import CarouselAssetServices
from fastapi import APIRouter, Depends, HTTPException
from app.config.logger import custom_logger
from app.api.schema.assets import ImageRequest, VideoRequest, CarouselRequest

logger = custom_logger()

router = APIRouter()

@router.get("/images")
async def get_image_hashes(
    integrationId: str,
    image_services: ImageServices = Depends(ImageServices)
):
    """
    Fetch image hashes from the database.
    """
    try:
        image_hashes = await image_services.get_image_hash(
            integrationId=integrationId,
        )

        return image_hashes

    except HTTPException as e:
        raise e
    except Exception as e:
        logger.error(f"Unexpected error in get_image_hashes route: {str(e)}", exc_info=True)
        raise HTTPException(status_code=500, detail="Internal Server Error")

@router.post("/images")
async def get_image_data(
    payload: ImageRequest,
    image_services: ImageServices = Depends(ImageServices)
):
    """
    Fetch image data from the API and store it in the database.
    """
    try:
        image_data = await image_services.get_image_data(
            integrationId=payload.integrationId,
            access_token=payload.access_token,
            image_hash=payload.image_hash
        )

        await image_services.store_image_data(
            integrationId=payload.integrationId,
            platform_id=payload.platform_id,
            ad_images=image_data
        )

        return image_data

    except HTTPException as e:
        raise e
    except Exception as e:
        logger.error(f"Unexpected error in get_image_data route: {str(e)}", exc_info=True)
        raise HTTPException(status_code=500, detail="Internal Server Error")

@router.get("/videos")
async def get_video_ids(
    integrationId: str,
    video_asset_services: VideoAssetServices = Depends(VideoAssetServices)
):
    """
    Fetch video ids from the database.
    """
    try:
        video_ids = await video_asset_services.get_video_ids(
            integrationId=integrationId,
        )

        return video_ids

    except HTTPException as e:
        raise e
    except Exception as e:
        logger.error(f"Unexpected error in get_video_ids route: {str(e)}", exc_info=True)
        raise HTTPException(status_code=500, detail="Internal Server Error")
    

@router.post("/videos")
async def get_video_data(
    payload: VideoRequest,
    video_asset_services: VideoAssetServices = Depends(VideoAssetServices)
):
    """
    Fetch video data from the API and store it in the database.
    """
    try:
        video_data = await video_asset_services.get_video_data(
            integrationId=payload.integrationId,
            access_token=payload.access_token,
            video_ids=payload.video_ids
        )

        await video_asset_services.store_video_data(
            integrationId=payload.integrationId,
            platform_id=payload.platform_id,
            ad_videos=video_data
        )

        return video_data

    except HTTPException as e:
        raise e
    except Exception as e:
        logger.error(f"Unexpected error in get_video_data route: {str(e)}", exc_info=True)
        raise HTTPException(status_code=500, detail="Internal Server Error")
    

@router.get("/carousels")
async def get_carousel_image_hashes(
    integrationId: str,
    carousel_asset_services: CarouselAssetServices = Depends(CarouselAssetServices)
):
    """
    Fetch carousel image hashes from the database.
    """
    try:
        carousel_image_hashes = await carousel_asset_services.get_carousel_image_hash(
            integrationId=integrationId,
        )

        return carousel_image_hashes

    except HTTPException as e:
        raise e
    except Exception as e:
        logger.error(f"Unexpected error in get_carousel_image_hashes route: {str(e)}", exc_info=True)
        raise HTTPException(status_code=500, detail="Internal Server Error")
    
@router.post("/carousels")
async def get_carousel_data(
    payload: CarouselRequest,
    carousel_asset_services: CarouselAssetServices = Depends(CarouselAssetServices)
):
    """
    Fetch carousel data from the API and store it in the database.
    """
    try:
        carousel_data = await carousel_asset_services.get_carousel_data(
            integrationId=payload.integrationId,
            access_token=payload.access_token,
            carousel_image_hash=payload.carousel_image_hash
        )

        await carousel_asset_services.store_carousel_data(
            integrationId=payload.integrationId,
            platform_id=payload.platform_id,
            ad_carousel=carousel_data
        )

        return carousel_data

    except HTTPException as e:
        raise e
    except Exception as e:
        logger.error(f"Unexpected error in get_carousel_data route: {str(e)}", exc_info=True)
        raise HTTPException(status_code=500, detail="Internal Server Error")