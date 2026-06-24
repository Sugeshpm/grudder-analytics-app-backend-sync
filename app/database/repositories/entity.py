""" Entity Repositories """

from fastapi import HTTPException
from app.config.logger import custom_logger
from bson import ObjectId
import traceback
from typing import Optional, List
from app.database.models.common.entity import Entity, Filter
from app.database.connection import serialize_document

logger = custom_logger()

class EntityRepositories: 
    def __init__(self):
        pass

    async def get_all(self, filters: Filter) -> List[dict]:
        """
        Fetch all entities based on filters and serialize ObjectId fields globally.
        """
        try:
            query = {}

            if isinstance(filters, dict):
                filters = Filter(**filters)

            if filters.platformId:
                pipeline = [
                    {"$match": {"isActive": True}},
                    {"$unwind": {"path": "$platforms", "preserveNullAndEmptyArrays": True}},
                    {"$match": {"platforms.platformId": ObjectId(filters.platformId)}},
                    {"$sort": {"level": 1}}
                ]
            else:
                if filters.name:
                    query["name"] = filters.name
                if filters.isActive is not None:
                    query["isActive"] = filters.isActive

                pipeline = [{"$match": query}, {"$sort": {"level": 1}}]

            entities = await Entity.aggregate(pipeline).to_list(None)
            return await serialize_document(entities)

        except Exception as e:
            logger.error(f"Error in fetching entities: {e}, Filters: {filters}")
            raise HTTPException(status_code=500, detail="Internal Server Error")
        
    async def get_by_id(self, entity_id: str) -> dict:
        """
        Fetch entity by id and serialize ObjectId fields globally.
        """
        try:
            entity = await Entity.find_one({"_id": ObjectId(entity_id)})
            return await serialize_document(entity)
        except Exception as e:
            logger.error(f"Error in get_entity_by_id: {e}\n{traceback.format_exc()}")
            raise HTTPException(status_code=500, detail="Internal Server Error")

