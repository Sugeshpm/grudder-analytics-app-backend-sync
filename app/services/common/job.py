

from app.database.repositories.jobs import JobsRepositories

class JobServices:
    """Service class for handling job-related operations."""

    def __init__(self):
        self.job_repo = JobsRepositories()

    async def create(self, jobs: dict) -> dict:
        """
        Create one or multiple jobs.
        """
        if isinstance(jobs, list):
            return await self.job_repo.create(jobs)
        else:
            return await self.job_repo.create(jobs)
        
    async def get_all(self, filters: dict) -> list:
        """
        Fetch all jobs based on filters.
        """
        return await self.job_repo.get_all(filters)

    async def get_by_id(self, job_id: str) -> dict:
        """
        Fetch job by id.
        """
        return await self.job_repo.get_by_id(job_id)
    

    async def update(self, job_id: str, job_data: dict) -> dict:
        """
        Update a job by ID.
        """
        return await self.job_repo.update(job_id, job_data)

    async def delete(self, job_id: str) -> dict:
        """"
        "Delete a job by ID.
        """
        return await self.job_repo.delete(job_id)
    