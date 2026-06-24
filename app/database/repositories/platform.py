"""This module contains the repository for the Platform collection."""

import traceback
from app.database.models.common.platform import Platform, Filter
from typing import Optional, List
from fastapi import HTTPException
from app.config.logger import custom_logger
from bson import ObjectId
from app.database.connection import serialize_document

logger  = custom_logger()


class PlatformRepositories:
    def __init__(self):
        pass

    async def get_all(self, filters: Filter) -> List[dict]:
        """
        Fetch all Platform based on filters and serialize ObjectId fields globally.
        """
        try:
            query = {}

            if isinstance(filters, dict):
                filters = Filter(**filters)

            if filters:
                if filters.name:
                    query["name"] = filters.name
                if filters.isActive is not None:
                    query["isActive"] = filters.isActive

            integrations = await Platform.find(query).to_list(None)
            return await serialize_document(integrations)

        except Exception as e:
            logger.error(f"Error in get_all_integrations: {e}\n{traceback.format_exc()}")
            raise HTTPException(status_code=500, detail="Internal Server Error") 

    async def get_by_id(self, platform_id: str) -> dict:
        """
        Fetch integration by id and serialize ObjectId fields globally.
        """
        try:
            integration = await Platform.find_one({"_id": ObjectId(platform_id)})
            return await serialize_document(integration)
        except Exception as e:
            logger.error(f"Error in fetching Integration: {e}\n{traceback.format_exc()}")
            raise HTTPException(status_code=500, detail="Internal Server Error")
