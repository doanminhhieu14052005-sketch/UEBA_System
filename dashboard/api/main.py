from __future__ import annotations

from fastapi import FastAPI, HTTPException, Query
from fastapi.middleware.cors import CORSMiddleware

from .jobs import EvaluationJobs
from .service import ArtifactService


service = ArtifactService()
jobs = EvaluationJobs(service)
app = FastAPI(title="UEBA Dashboard API", version="1.0.0")
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://127.0.0.1:5173", "http://localhost:5173"],
    allow_credentials=False,
    allow_methods=["GET", "POST"],
    allow_headers=["*"],
)


def _not_found(exc: Exception) -> HTTPException:
    return HTTPException(status_code=404, detail=str(exc))


@app.get("/api/health")
def health() -> dict:
    return {"status": "ok", "data_dir": str(service.data_dir), "panel_available": service.panel_path.exists()}


@app.get("/api/overview")
def overview() -> dict:
    return service.overview()


@app.get("/api/data-sources")
def data_sources() -> list[dict]:
    return service.data_sources()


@app.get("/api/models")
def models() -> list[dict]:
    return service.models()


@app.get("/api/models/{model}")
def model(model: str) -> dict:
    try:
        return service.model(model)
    except KeyError as exc:
        raise _not_found(exc) from exc


@app.get("/api/alerts")
def alerts(
    model: str = Query("lstm_vae"), page: int = Query(1, ge=1), page_size: int = Query(20, ge=1, le=100),
    user_query: str | None = None, severity: str | None = None, start: str | None = None, end: str | None = None,
) -> dict:
    try:
        return service.alerts(model, page, page_size, user_query, severity, start, end)
    except KeyError as exc:
        raise _not_found(exc) from exc
    except FileNotFoundError as exc:
        raise HTTPException(status_code=409, detail=str(exc)) from exc


@app.get("/api/alerts/{alert_id}")
def alert_detail(alert_id: str) -> dict:
    try:
        return service.alert_detail(alert_id)
    except (KeyError, ValueError, FileNotFoundError) as exc:
        raise _not_found(exc) from exc


@app.post("/api/evaluations/{model}", status_code=202)
def evaluate(model: str) -> dict:
    try:
        return jobs.start(model)
    except KeyError as exc:
        raise _not_found(exc) from exc
    except (ValueError, RuntimeError) as exc:
        raise HTTPException(status_code=409, detail=str(exc)) from exc


@app.get("/api/jobs/{job_id}")
def job(job_id: str) -> dict:
    result = jobs.get(job_id)
    if not result:
        raise HTTPException(status_code=404, detail="Không tìm thấy job.")
    return result
