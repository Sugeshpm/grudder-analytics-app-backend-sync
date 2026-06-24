"""This module contains the repository for the InsightField model."""

from app.database.models.common.insight_fields import Filter, InsightField
from fastapi import HTTPException
from app.config.logger import custom_logger
from bson import ObjectId
import traceback
from typing import Optional, List
from app.database.connection import serialize_document


logger  = custom_logger()

class InsightFieldRepositories:
    def __init__(self):
        pass

    async def get_all(self, filter: Filter) -> List[dict]:
        """
        Fetch all fields using an aggregation pipeline and serialize ObjectId fields globally.
        """
        try:
            query = {}  
            pipeline = []

            if isinstance(filter, dict):  
                filter = Filter(**filter)

            if filter:
                if filter.platform:
                    query["platform"] = ObjectId(filter.platform)
                    pipeline.append({'$match': {'platform': ObjectId(filter.platform)}})

                if filter.entity:
                    pipeline.append({'$unwind': '$Entity'})
                    pipeline.append({'$addFields': {'entityValues': {'$objectToArray': '$Entity'}}})

                    pipeline.append({
                        '$match': {
                            '$expr': {
                                '$in': [
                                    ObjectId(filter.entity),  
                                    {
                                        '$map': {
                                            'input': '$entityValues', 
                                            'as': 'e', 
                                            'in': '$$e.v'
                                        }
                                    }
                                ]
                            }
                        }
                    })

            pipeline.append({'$unset': ['Entity', 'entityValues', 'platform', 'createdAt', 'updatedAt']})
           
            if not pipeline:
                fields = await InsightField.find(query).to_list(None)
            else:
                fields = await InsightField.aggregate(pipeline).to_list(None)
            
            return await serialize_document(fields)
        
        except Exception as e:
            logger.error(f"Error in get_all_fields: {e}\n{traceback.format_exc()}")
            raise HTTPException(status_code=500, detail="Internal Server Error")
