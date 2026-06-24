"""This module defines the controller for the identity services."""

from app.services.meta.identities import IdentityServices
from typing import Optional
from fastapi import APIRouter, Depends, HTTPException

router = APIRouter()

@router.get("/active-identities")
async def get_active_identities(
    entity_id: str,
    integrationId: str,
    access_token: str,
    onboarded_date: Optional[str] = None,
    current_date: Optional[str] = None,
    start_date: Optional[str] = None,
    end_date: Optional[str] = None,
    last_sync_date: Optional[str] = None,
    identity_services: IdentityServices = Depends(IdentityServices)
):
    """
    Fetch all active identities.
    """
    try:
        return await identity_services.get_active_identities(
            entity_id, integrationId, access_token, onboarded_date, current_date, start_date, end_date, last_sync_date
        )
    except Exception as e:
        raise HTTPException(status_code=500, detail="Internal Server Error")

