from typing import Optional

from pydantic import BaseModel


class RunRequest(BaseModel):
    urls: list[str]


class DraftResult(BaseModel):
    url: str
    company_name: str
    signal: Optional[str] = None
    subject: Optional[str] = None
    body: Optional[str] = None
    status: str
    error: Optional[str] = None


class JobStatus(BaseModel):
    job_id: str
    total: int
    done: int
    failed: int
    results: list[DraftResult]
