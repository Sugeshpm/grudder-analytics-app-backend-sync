"""
This module contains the services for the entity model."""


from app.database.repositories.entity import EntityRepositories
from typing import List


class EntityServices:

    def __init__(self):
        self.entity_repo = EntityRepositories()

    async def get_all(self, filters: dict) -> List[dict]:
        """
        Fetch all entities based on filters.
        """
        return await self.entity_repo.get_all(filters)

    async def get_by_id(self, entity_id: str) -> dict:
        """
        Fetch entity by id.
        """
        return await self.entity_repo.get_by_id(entity_id)