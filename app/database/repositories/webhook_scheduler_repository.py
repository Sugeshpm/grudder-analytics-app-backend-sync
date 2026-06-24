


from typing import List
from app.database.connection import serialize_document
from app.database.models.common.webhook_scheduler import WebhookScheduler
from bson import ObjectId

class WebhookSchedulerRepository:
    def __init__(self):
        pass

    async def create(self, webhook_scheduler: WebhookScheduler) -> WebhookScheduler:
        created_webhook_scheduler = await WebhookScheduler.insert(webhook_scheduler)
        return await serialize_document(created_webhook_scheduler)
    
    async def update_partial(self, id: str, update_data: dict) -> WebhookScheduler: 
        webhook_scheduler = await WebhookScheduler.find_one({"_id": ObjectId(id)})
        if not webhook_scheduler:
            return None
        await webhook_scheduler.update({"$set": update_data})
        updated_webhook_scheduler = await WebhookScheduler.find_one({"_id": ObjectId(id)})
        return await serialize_document(updated_webhook_scheduler)

    async def get_all(self) -> List[WebhookScheduler]:
        webhook_schedulers = await WebhookScheduler.find().to_list(None)
        return await serialize_document(webhook_schedulers)

    async def get_by_id(self, id: str) -> WebhookScheduler:
        webhook_scheduler = await WebhookScheduler.find_one({"_id": ObjectId(id)})
        return await serialize_document(webhook_scheduler)