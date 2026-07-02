import csv
import io
import logging

from fastapi import BackgroundTasks, FastAPI, File, HTTPException, UploadFile
from fastapi.responses import StreamingResponse

from coldsignal.api import worker
from coldsignal.api.schemas import DraftResult, JobStatus, RunRequest

logging.basicConfig(level=logging.INFO)

app = FastAPI(title="ColdSignal API", version="0.1.0", docs_url="/docs")


@app.post("/run", response_model=JobStatus, summary="Submit a batch of URLs")
async def run_batch(request: RunRequest, background_tasks: BackgroundTasks):
    job_id = worker.create_job(request.urls)
    background_tasks.add_task(worker.process_job, job_id, request.urls)
    job = worker.get_job(job_id)
    return JobStatus(job_id=job_id, total=job["total"], done=0, failed=0, results=[])


@app.post("/run/csv", summary="Submit a CSV file with a 'url' column")
async def run_csv(background_tasks: BackgroundTasks, file: UploadFile = File(...)):
    content = await file.read()
    reader = csv.DictReader(io.StringIO(content.decode()))
    urls = [row["url"] for row in reader if "url" in row and row["url"]]
    if not urls:
        raise HTTPException(status_code=400, detail="CSV must have a 'url' column with at least one row")
    job_id = worker.create_job(urls)
    background_tasks.add_task(worker.process_job, job_id, urls)
    return {"job_id": job_id, "total": len(urls)}


@app.get("/jobs/{job_id}", response_model=JobStatus, summary="Check job status and results")
async def get_job(job_id: str):
    job = worker.get_job(job_id)
    if not job:
        raise HTTPException(status_code=404, detail="Job not found")
    return JobStatus(
        job_id=job_id,
        total=job["total"],
        done=job["done"],
        failed=job["failed"],
        results=[DraftResult(**r) for r in job["results"]],
    )


@app.get("/jobs/{job_id}/export", summary="Download job results as CSV")
async def export_csv(job_id: str):
    job = worker.get_job(job_id)
    if not job:
        raise HTTPException(status_code=404, detail="Job not found")

    output = io.StringIO()
    fieldnames = ["url", "company_name", "signal", "subject", "body", "status", "error"]
    writer = csv.DictWriter(output, fieldnames=fieldnames)
    writer.writeheader()
    for r in job["results"]:
        writer.writerow({k: r.get(k, "") for k in fieldnames})

    output.seek(0)
    return StreamingResponse(
        iter([output.getvalue()]),
        media_type="text/csv",
        headers={"Content-Disposition": f"attachment; filename=coldsignal_{job_id}.csv"},
    )
