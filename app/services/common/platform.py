

from app.database.repositories.platform import PlatformRepositories

from typing import List

class PlatformServices:

    def __init__(self):
        self.integration_repo = PlatformRepositories()

    async def get_all(self, filters: dict) -> List[dict]:
        """
        Fetch all platform based on filters.
        """
        return await self.integration_repo.get_all(filters)
    
    async def get_by_id(self, integration_id: str) -> dict:
        """
        Fetch platform by id.
        """
        return await self.integration_repo.get_by_id(integration_id)
