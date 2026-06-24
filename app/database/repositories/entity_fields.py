"""This module contains the repository for entity fields."""

from app.database.models.common.entity_fields import EntityField, Filter
from app.database.models.common.insight_fields import InsightField
from fastapi import HTTPException
from app.config.logger import custom_logger
from bson import ObjectId
import traceback
from typing import Optional, List
from app.database.connection import serialize_document

logger  = custom_logger()


class EntityFieldRepositories:
    def __init__(self):
        pass

    async def get_all(self, filter: Filter) -> List[dict]:
        """
        Fetch all fields and serialize ObjectId fields globally.
        """
        try:
            query = {}
            if isinstance(filter, dict):  
                filter = Filter(**filter)

            if filter:
                if filter.entity:
                    query["entity"] = ObjectId(filter.entity)  
                if filter.platform:
                    query["platform"] = ObjectId(filter.platform)  

            fields = await EntityField.find(query).to_list(None)
            return await serialize_document(fields)

        except Exception as e:
            logger.error(f"Error in get_all_fields: {e}\n{traceback.format_exc()}")
            raise HTTPException(status_code=500, detail="Internal Server Error")
        
