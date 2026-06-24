"""This module contains the services for the insight fields."""

from app.database.repositories.insight_fields import InsightFieldRepositories

class InsightFieldServices:

    def __init__(self):
        self.insight_field_repo = InsightFieldRepositories()

    async def get_all(self, filter: dict) -> list:
        """
        Fetch all fields based on filters.
        """
        return await self.insight_field_repo.get_all(filter)