"""HTTP API: departments submit texts and fetch the summaries."""
from contextlib import asynccontextmanager

from fastapi import FastAPI, Header, HTTPException, Query, Response
from pydantic import BaseModel, Field

from app import config
from app.store import JobStore


class JobIn(BaseModel):
    department: str = Field(min_length=1, max_length=64, pattern=r"^[a-z0-9-]+$")
    text: str = Field(min_length=1, max_length=20_000)


def create_app(store: JobStore | None = None) -> FastAPI:
    @asynccontextmanager
    async def lifespan(app: FastAPI):
        app.state.store = store or JobStore(config.load().db_path)
        app.state.store.init()
        yield

    app = FastAPI(title="Summary jobs API", version="1.0.0", lifespan=lifespan)

    @app.post("/v1/jobs", status_code=202)
    def submit(job: JobIn, response: Response, idempotency_key: str | None = Header(default=None, max_length=128)):
        created_job, created = app.state.store.create(job.department, job.text, idempotency_key)
        if not created:
            response.status_code = 200
        response.headers["Location"] = f"/v1/jobs/{created_job['id']}"
        return created_job

    @app.get("/v1/jobs/{job_id}")
    def get_job(job_id: str):
        job = app.state.store.get(job_id)
        if job is None:
            raise HTTPException(status_code=404, detail="job not found")
        return job

    @app.get("/v1/jobs")
    def list_jobs(department: str, page: int = Query(1, ge=1), page_size: int = Query(20, ge=1, le=100)):
        return {"page": page, "page_size": page_size,
                "items": app.state.store.list(department, page, page_size)}

    @app.get("/v1/stats")
    def stats():
        return app.state.store.stats()

    @app.get("/health")
    def health():
        app.state.store.ping()
        return {"status": "ok"}

    return app


app = create_app()
