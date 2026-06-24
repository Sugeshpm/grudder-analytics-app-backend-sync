"""This module contains the repository for the integrations collection."""

import traceback
from app.database.models.common.integration import Integration, Filter
from typing import Optional, List
from fastapi import HTTPException
from app.config.logger import custom_logger
from bson import ObjectId
from app.database.connection import serialize_document

logger  = custom_logger()


class IntegrationRepositories:
    def __init__(self):
        pass

    async def get_all(self, filters: Filter) -> List[dict]:
        """
        Fetch all integrations based on filters and serialize ObjectId fields globally.
        """
        try:
            query = {}

            if isinstance(filters, dict):
                filters = Filter(**filters)

            if filters:
                if filters.name:
                    query["name"] = filters.name
                if filters.platform:
                    query["platform"] = ObjectId(filters.platform)
                if filters.organizationId:
                    query["organizationId"] = ObjectId(filters.organizationId)
                if filters.accountId:
                    query["accountId"] = ObjectId(filters.accountId)
                if filters.syncStatus:
                    query["syncStatus"] = filters.syncStatus
                if filters.tokenStatus:
                    query["tokenStatus"] = filters.tokenStatus
                if filters.status is not None:
                    query["status"] = filters.status

            integrations = await Integration.find(query).to_list(None)
            return await serialize_document(integrations)

        except Exception as e:
            logger.error(f"Error in get_all_integrations: {e}\n{traceback.format_exc()}")
            raise HTTPException(status_code=500, detail="Internal Server Error")        

    async def get_by_id(self, integration_id: str) -> dict:
        """
        Fetch integration by id and serialize ObjectId fields globally.
        """
        try:
            integration = await Integration.find_one({"_id": ObjectId(integration_id)})
            return await serialize_document(integration)
        except Exception as e:
            logger.error(f"Error in fetching Integration: {e}\n{traceback.format_exc()}")
            raise HTTPException(status_code=500, detail="Internal Server Error")
        
    async def update(self, integration_id: str, data: dict) -> Optional[Integration]:
        """Update an integration by ID"""
        try:
            integration = await Integration.find_one({"_id": ObjectId(integration_id)})
            if not integration:
                raise HTTPException(status_code=404, detail="Integration not found")

            await integration.update({"$set": data})

            return await Integration.find_one({"_id": ObjectId(integration_id)})

        except Exception as e:
            logger.error(
                "Error occurred while updating integration with ID %s: %s", integration_id, str(e)
            )
            logger.error("Traceback: %s", traceback.format_exc())
            raise HTTPException(status_code=500, detail="Internal server error") from e
