"""
This is the main entry point of the FastAPI application.
"""

from app.services.common.webhook_scheduler.webhook_scheduler_service_hooks import WebhookSchedulerServiceHooks
from fastapi import FastAPI, WebSocket
from fastapi.middleware.cors import CORSMiddleware
from contextlib import asynccontextmanager
from app.database.connection import initialize_connection
from app.config.logger import custom_logger
from app.api.routes import v1_api_router
from app.config.env import API_VERSION
from app.services.web_socket.socket import connections
from app.cron.cron import CronServices

cron_services = CronServices()


logger = custom_logger()

# Database connection lifecycle
@asynccontextmanager
async def database_lifespan():
    await initialize_connection()
    logger.info("🚀 Successfully connected to the database.")
    yield
    logger.info("🛑 Database connection is gracefully closing.")

# Task scheduler lifecycle
@asynccontextmanager
async def task_lifespan():
    logger.info("🛠️ Initiating scheduler...")
    await cron_services.start_scheduler()
    logger.info("✅ Scheduler started.")
    yield
    logger.info("🛑 Scheduler stopping after app shutdown.")


# WebSocket connection lifecycle (uses shared `connections` from scheduler.py)
@asynccontextmanager
async def websocket_lifespan():
    logger.info("🔗 WebSocket manager started.")
    yield  
    connections.clear()
    logger.info("🛑 WebSocket manager shutting down.")

# Server lifecycle
@asynccontextmanager
async def server_lifespan(app: FastAPI):
    logger.info("🚀 Grudder Analytics Sync server is starting.")
    webhook_scheduler_service_hooks = WebhookSchedulerServiceHooks()
    await webhook_scheduler_service_hooks.init_webhook_scheduler()
    yield
    logger.info("🛑 Grudder Analytics Sync server is shutting down.")

# Main lifespan manager that ties everything together
@asynccontextmanager
async def lifespan(app: FastAPI):
    async with database_lifespan(), task_lifespan(), websocket_lifespan(), server_lifespan(app):
        yield


# FastAPI app configuration
app = FastAPI(
    title="Grudder Analytics API",
    description="This API provides analytics services.",
    version=API_VERSION,
    lifespan=lifespan,
)

# WebSocket endpoint (uses shared `connections` from scheduler.py)
@app.websocket("/ws")
async def websocket_endpoints(websocket: WebSocket):
    await websocket.accept()
    connections.add(websocket)
    logger.info(f"📡 WebSocket connected: {websocket.client}")

    try:
        while True:
            await websocket.receive_text()
    except Exception:
        pass
    finally:
        connections.discard(websocket)
        logger.info(f"❌ WebSocket disconnected: {websocket.client}")

# CORS middleware configuration
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*", "http://localhost:5173", "https://g969mkzp-5173.inc1.devtunnels.ms"],
    allow_credentials=False,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Include the API router
app.include_router(v1_api_router)
