from typing import List

from app.database.repositories.webhook_scheduler_repository import WebhookSchedulerRepository
from app.database.models.common.webhook_scheduler import WebhookScheduler


class WebhookSchedulerService:
    def __init__(self):
        self.webhook_scheduler_repository = WebhookSchedulerRepository()

    async def create(self, webhook_scheduler: WebhookScheduler) -> WebhookScheduler:
        return await self.webhook_scheduler_repository.create(webhook_scheduler)

    async def update_partial(self, id: str, update_data: dict) -> WebhookScheduler:
        return await self.webhook_scheduler_repository.update_partial(id, update_data)

    async def get_all(self) -> List[WebhookScheduler]:
        return await self.webhook_scheduler_repository.get_all()

    async def get_by_id(self, id: str) -> WebhookScheduler:
        return await self.webhook_scheduler_repository.get_by_id(id)
    
    