"""Background job registry.

Runs callables in daemon threads and persists status to JSON files so the
Streamlit UI can check progress without blocking.

Usage
-----
from soilsens.src.services import jobs as J

job_id = J.submit("experiment_id", my_fn, arg1, kwarg=value)
info   = J.status(job_id)   # {status, started, completed, error, result}
latest = J.latest_completed("experiment_id")
"""
import json
import threading
import time
import traceback
import uuid
from pathlib import Path

_JOBS_DIR = Path(__file__).resolve().parents[3] / "results" / "jobs"
_JOBS_DIR.mkdir(parents=True, exist_ok=True)

_STATUS_PENDING   = "pending"
_STATUS_RUNNING   = "running"
_STATUS_DONE      = "done"
_STATUS_ERROR     = "error"


def _job_path(job_id: str) -> Path:
    return _JOBS_DIR / f"{job_id}.json"


def _write(job_id: str, data: dict) -> None:
    _job_path(job_id).write_text(json.dumps(data, indent=2, default=str))


def _run(job_id: str, experiment_id: str, fn, args, kwargs) -> None:
    data = {
        "job_id": job_id,
        "experiment_id": experiment_id,
        "status": _STATUS_RUNNING,
        "started": time.time(),
        "completed": None,
        "error": None,
        "result": None,
    }
    _write(job_id, data)
    try:
        result = fn(*args, **kwargs)
        data["status"]    = _STATUS_DONE
        data["completed"] = time.time()
        data["result"]    = result
    except Exception:
        data["status"]    = _STATUS_ERROR
        data["completed"] = time.time()
        data["error"]     = traceback.format_exc()
    _write(job_id, data)


def submit(experiment_id: str, fn, *args, **kwargs) -> str:
    """Submit *fn* to run in a background thread and return a job_id."""
    job_id = str(uuid.uuid4())[:12]
    _write(job_id, {
        "job_id": job_id,
        "experiment_id": experiment_id,
        "status": _STATUS_PENDING,
        "started": None,
        "completed": None,
        "error": None,
        "result": None,
    })
    t = threading.Thread(target=_run, args=(job_id, experiment_id, fn, args, kwargs),
                         daemon=True)
    t.start()
    return job_id


def status(job_id: str) -> dict:
    """Return the status dict for a job_id, or {'status': 'not_found'} if missing."""
    p = _job_path(job_id)
    if not p.exists():
        return {"status": "not_found"}
    return json.loads(p.read_text())


def latest_completed(experiment_id: str) -> dict | None:
    """Return the most recently completed job for *experiment_id*, or None."""
    candidates = []
    for p in _JOBS_DIR.glob("*.json"):
        try:
            d = json.loads(p.read_text())
        except Exception:
            continue
        if d.get("experiment_id") == experiment_id and d.get("status") == _STATUS_DONE:
            candidates.append(d)
    if not candidates:
        return None
    return max(candidates, key=lambda d: d.get("completed") or 0)


def all_jobs(experiment_id: str | None = None) -> list[dict]:
    """Return all jobs, optionally filtered by experiment_id, newest first."""
    out = []
    for p in _JOBS_DIR.glob("*.json"):
        try:
            d = json.loads(p.read_text())
        except Exception:
            continue
        if experiment_id is None or d.get("experiment_id") == experiment_id:
            out.append(d)
    return sorted(out, key=lambda d: d.get("started") or 0, reverse=True)
