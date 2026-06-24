

from app.database.repositories.sync_log import SyncLogRepositories

class SyncLogServices:
    def __init__(self):
        self.sync_log_repositories = SyncLogRepositories()

    async def update(self, integration_id: str, entity_id: str, platform_id:str, success: bool = False):
        """
        Function to update the sync log for the integration.
        """
        return await self.sync_log_repositories.update(integration_id, entity_id, platform_id, success)

    async def get_all(self, filters: dict):
        """
        Function to get the sync log for the integration.
        """
        return await self.sync_log_repositories.get_all(filters)