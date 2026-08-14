from __future__ import annotations

import subprocess
import sys
import threading
import uuid
from datetime import datetime
from typing import Any

from .service import ArtifactService, _clean


class EvaluationJobs:
    def __init__(self, service: ArtifactService) -> None:
        self.service = service
        self.jobs: dict[str, dict[str, Any]] = {}
        self.active_job: str | None = None
        self.lock = threading.Lock()

    def start(self, model: str) -> dict[str, Any]:
        descriptor = self.service.model(model)
        if descriptor["status"] == "pending":
            raise ValueError("Model này đang chờ train nên chưa thể đánh giá.")
        if not descriptor["score_available"]:
            raise ValueError("Chưa có score artifact; hãy export score trước khi đánh giá.")
        with self.lock:
            if self.active_job:
                raise RuntimeError("Đang có một job đánh giá khác chạy.")
            job_id = uuid.uuid4().hex
            job = {"id": job_id, "model": model, "status": "queued", "created_at": datetime.now().astimezone().isoformat(), "output": None, "error": None}
            self.jobs[job_id] = job
            self.active_job = job_id
        threading.Thread(target=self._run, args=(job_id,), daemon=True).start()
        return _clean(job)

    def get(self, job_id: str) -> dict[str, Any] | None:
        job = self.jobs.get(job_id)
        return _clean(job.copy()) if job else None

    def _run(self, job_id: str) -> None:
        job = self.jobs[job_id]
        job["status"] = "running"
        job["started_at"] = datetime.now().astimezone().isoformat()
        try:
            if job["model"] in {"lstm_vae", "vgae", "stl"}:
                command = [sys.executable, "models/evaluate_p9.py", "--model", job["model"], "--data-dir", str(self.service.data_dir)]
                run = subprocess.run(command, cwd=self.service.root, text=True, capture_output=True, check=True)
                job["output"] = (run.stdout or run.stderr or "Đánh giá hoàn tất.")[-4000:]
            else:
                self.service.evaluate_p7(job["model"])
                job["output"] = "Đánh giá lại từ score P7 export hoàn tất."
            job["status"] = "success"
        except Exception as exc:  # pragma: no cover - exercised through API integration
            job["status"] = "error"
            job["error"] = str(exc)
        finally:
            job["finished_at"] = datetime.now().astimezone().isoformat()
            with self.lock:
                self.active_job = None
