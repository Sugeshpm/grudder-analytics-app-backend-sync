from fastapi import APIRouter, HTTPException
from app.config.env import API_VERSION, APPLICATION_NAME

# Meta API Controllers
from app.api.controllers.meta.identities import router as identity_router
from app.api.controllers.meta.entity_metadata import router as entity_metadata_router
from app.api.controllers.meta.entity_insights import router as entity_insights_router
from app.api.controllers.meta.creatives import router as creative_router
from app.api.controllers.meta.assets import router as asset_router
from app.api.controllers.meta.sync_log import router as sync_log_router

# Google API Controllers
from app.api.controllers.google.access_token import router as access_token_router
from app.api.controllers.google.entity_metadata import router as google_entity_metadata_router
from app.api.controllers.google.entity_insights import router as google_entity_insights_router

# Common API Controllers
from app.api.controllers.common_controllers.sync import router as sync_router
from app.api.controllers.common_controllers.integration import router as integration_router
from app.api.controllers.common_controllers.webhook_scheduler_controller import router as webhook_scheduler

v1_api_router = APIRouter(prefix=f"/api/{API_VERSION}")

# API Version and Application Name Endpoint
v1_api_router.add_api_route("/", endpoint=lambda: {"version": API_VERSION, "name": APPLICATION_NAME})

# Meta API Routes
v1_api_router.include_router(identity_router, prefix="/meta/identities", tags=["Meta"])
v1_api_router.include_router(entity_metadata_router, prefix="/meta/entity-metadata", tags=["Meta"])
v1_api_router.include_router(entity_insights_router, prefix="/meta/entity-insights", tags=["Meta"])
v1_api_router.include_router(creative_router, prefix="/meta/creatives", tags=["Meta"])
v1_api_router.include_router(asset_router, prefix="/meta/assets", tags=["Meta"])
v1_api_router.include_router(sync_log_router, prefix="/meta/sync-logs", tags=["Meta"])

# Google API Routes
v1_api_router.include_router(access_token_router, prefix="/google", tags=["Google"])
v1_api_router.include_router(google_entity_metadata_router, prefix="/google/entity-metadata", tags=["Google"])
v1_api_router.include_router(google_entity_insights_router, prefix="/google/entity-insights", tags=["Google"])

# Common API Routes
v1_api_router.include_router(integration_router, prefix="/integration", tags=["Common"])
v1_api_router.include_router(sync_router, prefix="/sync", tags=["Common"])
v1_api_router.include_router(webhook_scheduler, prefix="/webhook-schedulers",tags=["Common"])