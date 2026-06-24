"""
    Jobs Repositories
    """


import traceback
from app.database.models.common.jobs import Job, Filter
from typing import Optional, List, Union
from fastapi import HTTPException
from app.config.logger import custom_logger
from bson import ObjectId
from app.database.connection import serialize_document

logger  = custom_logger()


class JobsRepositories:
    def __init__(self):
        pass

    async def create(self, jobs: Union[Job, List[Job], dict, List[dict]]):
        """Create one or multiple jobs"""
        try:
            if isinstance(jobs, list):
                # Ensure each job in the list is an instance of Job
                jobs = [Job(**job) if isinstance(job, dict) else job for job in jobs]
                result = await Job.insert_many(jobs)
                return [await serialize_document(job) for job in jobs]
            else:
                # Convert dictionary to Job instance if necessary
                if isinstance(jobs, dict):
                    jobs = Job(**jobs)  
                result = await Job.insert_one(jobs)
                return await serialize_document(jobs)
        except Exception as e:
            logger.error("Error occurred while creating job(s): %s\n%s", str(e), traceback.format_exc())
            raise HTTPException(status_code=500, detail="Internal server error") from e
        
    async def get_all(self, filters: Filter) -> List[dict]:
        """
        Fetch all jobs based on filters and serialize ObjectId fields globally.
        """
        try:
            query = {}
            if isinstance(filters, dict):  
                filters = Filter(**filters)

            if filters:
                if filters.Job_id:
                    query["Job_id"] = filters.Job_id
                if filters.status:
                    query["status"] = filters.status
                if filters.integration_id:
                    query["integration_id"] = ObjectId(filters.integration_id)  

            jobs = await Job.find(query).to_list(None)
            return await serialize_document(jobs)

        except Exception as e:
            logger.error(f"Error in get_all_jobs: {e}\n{traceback.format_exc()}")
            raise HTTPException(status_code=500, detail="Internal Server Error")
        

    async def get_by_id(self, job_id: str) -> dict:
        """
        Fetch job by id and serialize ObjectId fields globally.
        """
        try:
            job = await Job.find_one({"_id": ObjectId(job_id)})
            return await serialize_document(job)
        except Exception as e:
            logger.error(f"Error in get_job_by_id: {e}\n{traceback.format_exc()}")
            raise HTTPException(status_code=500, detail="Internal Server Error")
        
    async def update(self, job_id: str, job_data: dict) -> dict:
        """Update a job by ID"""
        try:
            job = await Job.find_one({"id": ObjectId(job_id)})
            if not job:
                raise HTTPException(status_code=404, detail="Job not found")
            
            for key, value in job_data.items():
                setattr(job, key, value)
            
            await job.save()
            return await serialize_document(job)
        except Exception as e:
            logger.error(f"Error in updating job: {e}\n{traceback.format_exc()}")
            raise HTTPException(status_code=500, detail="Internal Server Error")
        
    async def delete(self, job_id: str) -> dict:
        """Delete a job by ID"""
        try:
            job = await Job.find_one({"id": ObjectId(job_id)})
            if not job:
                raise HTTPException(status_code=404, detail="Job not found")
            
            await job.delete()
            return {"detail": "Job deleted successfully"}
        except Exception as e:
            logger.error(f"Error in deleting job: {e}\n{traceback.format_exc()}")
            raise HTTPException(status_code=500, detail="Internal Server Error")