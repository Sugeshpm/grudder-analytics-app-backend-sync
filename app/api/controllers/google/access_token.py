"""This module defines the routes for fetching access token from the database."""

from app.utils.access_token import AccessTokenServices
from fastapi import APIRouter, Depends, HTTPException
from app.config.logger import custom_logger
from app.utils.token_debug import refresh_token_status

logger = custom_logger()

router = APIRouter()

@router.get("/access-token")
async def get_access_token(
    integrationId: str,
    access_token_services: AccessTokenServices = Depends(AccessTokenServices)
):
    """
    Fetch access token from the database.
    """
    try:
        access_token = await access_token_services.get_access_token(
            integrationId=integrationId,
        )

        return access_token

    except HTTPException as e:
        raise e
    except Exception as e:
        logger.error(f"Unexpected error in get_access_token route: {str(e)}", exc_info=True)
        raise HTTPException(status_code=500, detail="Internal Server Error")
    
@router.get("/refresh-token-status")
async def check_refresh_token_status(
    refresh_token: str,
):
    """
    Check the status of the refresh token.
    """
    try:
        status = await refresh_token_status(refresh_token=refresh_token)
        return status
    except Exception as e:
        logger.error(f"Error checking refresh token status: {str(e)}", exc_info=True)
        raise HTTPException(status_code=500, detail="Internal Server Error")