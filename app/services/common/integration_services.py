from app.database.repositories.integrations import IntegrationRepositories

from typing import List

class IntegrationServices:

    def __init__(self):
        self.integration_repo = IntegrationRepositories()

    async def get_all(self, filters: dict) -> List[dict]:
        """
        Fetch all integrations based on filters.
        """
        return await self.integration_repo.get_all(filters)

    async def get_by_id(self, integration_id: str) -> dict:
        """
        Fetch integration by id.
        """
        return await self.integration_repo.get_by_id(integration_id)
    
    async def update(self, integration_id: str, data: dict):
        """
        Update an integration by ID.
        """
        return await self.integration_repo.update(integration_id, data)
    
    async def get_access_token(self, integration_id: str) -> str:
        """
        Fetch access token for a given integration ID.
        """
        integration = await self.get_by_id(integration_id)
        return integration.get("accessToken")