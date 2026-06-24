

from app.database.models.common.sync_log import SyncLog, Filter
from app.database.connection import serialize_document

import traceback
from datetime import datetime
from bson import ObjectId
from app.config.logger import custom_logger
from fastapi import HTTPException
from app.database.models.common.sync_log import SyncLog, Entitylogs
from typing import List
from app.database.models.common.integration import Integration
from app.services.common.entity_services import EntityServices
from app.services.common.integration_services import IntegrationServices


logger = custom_logger()

class SyncLogRepositories:
    def __init__(self):
        self.entity_services = EntityServices()
    
    async def get_all(self, filter: Filter) -> List[dict]:
        """
        Fetch all sync logs and serialize ObjectId fields globally.
        """
        try:
            query = {}
            if isinstance(filter, dict):  
                filter = Filter(**filter)

            if filter:
                if filter.integrationId:
                    query["integrationId"] = ObjectId(filter.integrationId)  
                if filter.platformId:
                    query["platform"] = ObjectId(filter.platformId)  

            logs = await SyncLog.find(query).to_list(None)
            return await serialize_document(logs)

        except Exception as e:
            logger.error(f"Error in get_all_sync_logs: {e}\n{traceback.format_exc()}")
            raise HTTPException(status_code=500, detail="Internal Server Error")        

    async def update(self, integrationId: str, entity_id: str, platform_id:str, success: bool = False):
        """
        Updates the sync status for a specific entity. 
        """
        integration_id = ObjectId(integrationId)
        current_time = datetime.utcnow()
        status = "Success" if success else "Failed"

        try:
            entity_details = await self.entity_services.get_by_id(entity_id)
            entity_name = entity_details["name"]

            # Fetch or create the sync record
            sync_record = await SyncLog.find_one({'integrationId': integration_id})
            if not sync_record:
                sync_record = SyncLog(
                    integrationId=integration_id,
                    platformId=ObjectId(platform_id),
                    logs=[],
                    createdAt=current_time,
                    updatedAt=current_time
                )

            # Update or add the entity log
            entity_log = next((log for log in sync_record.logs if log.entity_name == entity_name), None)
            if entity_log:
                if success:
                    entity_log.last_sync_at = current_time  
                entity_log.status = status
            else:
                sync_record.logs.append(Entitylogs(
                    entity_name=entity_name,
                    last_sync_at=current_time if success else None, 
                    status=status,
                    error_message=None if success else f"Failed to sync {entity_name}."
                ))

            sync_record.updatedAt = current_time
            await sync_record.save()

        
            # logger.info(f"Sync data updated for integrationId {integrationId}, entity {entity_name}, status: {status}")
        except Exception as e:
            logger.error(f"Error updating sync data for integrationId {integrationId}, entity {entity_name}: {str(e)}")
            raise

    




