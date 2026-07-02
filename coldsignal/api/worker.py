import logging
import uuid

from coldsignal.pipeline import run as pipeline_run

logger = logging.getLogger(__name__)

# In-memory job store.
# For multi-process or persistent jobs, swap with Redis (e.g. arq or celery).
_jobs: dict[str, dict] = {}


def create_job(urls: list[str]) -> str:
    job_id = str(uuid.uuid4())
    _jobs[job_id] = {"total": len(urls), "done": 0, "failed": 0, "results": []}
    return job_id


def get_job(job_id: str) -> dict | None:
    return _jobs.get(job_id)


async def process_job(job_id: str, urls: list[str]) -> None:
    """Run the pipeline for every URL in the job, updating status in-place."""
    for url in urls:
        try:
            result = await pipeline_run(url.strip())
            _jobs[job_id]["results"].append(result)
            if result["status"] == "failed":
                _jobs[job_id]["failed"] += 1
            else:
                _jobs[job_id]["done"] += 1
        except Exception as e:
            logger.error("worker job=%s url=%s error=%s", job_id, url, e)
            _jobs[job_id]["failed"] += 1
            _jobs[job_id]["results"].append(
                {
                    "url": url,
                    "company_name": "",
                    "signal": None,
                    "subject": None,
                    "body": None,
                    "status": "failed",
                    "error": str(e),
                }
            )
