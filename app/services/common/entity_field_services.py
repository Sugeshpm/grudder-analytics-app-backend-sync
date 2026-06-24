

from app.database.repositories.entity_fields import EntityFieldRepositories


class EntityFieldServices:

    def __init__(self):
        self.entity_field_repo = EntityFieldRepositories()

    async def get_all(self, filter: dict) -> list:
        """
        Fetch all fields based on filters.
        """
        return await self.entity_field_repo.get_all(filter)


