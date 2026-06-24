
"""
This module contains the API routes for sync logs."""

from app.services.common.sync_logs import SyncLogServices
from fastapi import APIRouter, Query

router = APIRouter()

@router.get("/sync-logs")
async def get_sync_logs(
    integration_id: str = Query(None, description="Filter by integration ID"),
    platform_id: str = Query(None, description="Filter by platform ID"),
):
    """
    Fetch all sync logs with optional filters.
    """
    sync_log_services = SyncLogServices()
    filters = {}
    if integration_id:
        filters["integrationId"] = integration_id
    if platform_id:
        filters["platformId"] = platform_id

    return await sync_log_services.get_all(filters)