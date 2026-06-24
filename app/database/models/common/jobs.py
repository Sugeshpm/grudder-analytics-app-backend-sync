"""Job model for storing job information."""

from datetime import datetime
from beanie import Document
from pydantic import BaseModel, Field
from typing import Optional
from bson import ObjectId
from app.config.env import JOB_COLLECTION

class Job(Document):
    """Job model for storing job information."""

    job_id: str 
    integration_id: str 
    status: str
    exception: Optional[str] = None

    class Settings:
        name = JOB_COLLECTION

class Filter(BaseModel):
    """Filter model for querying jobs."""

    integration_id: Optional[str] = Field(None, description="Filter by integration ID")
    Job_id: Optional[str] = Field(None, description="Filter by job ID")
    status: Optional[str] = Field(None, description="Filter by job status")
    