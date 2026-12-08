"""
utils/progress.py — Thread-safe in-memory real-time pipeline progress tracker.
Each analysis request gets a unique request_id.
Pipeline steps call update() as they complete.
Frontend polls GET /progress/{request_id} every 1.5s.
"""
import threading
import time
from typing import Dict, Any, Optional

_TTL_SECONDS = 3600
_lock = threading.Lock()
_store: Dict[str, Dict[str, Any]] = {}

STEPS = [
    (1,  "Detecting financial statement pages"),
    (2,  "Extracting financial data via Gemini AI"),
    (3,  "Validating extracted figures"),
    (4,  "Computing financial ratios"),
    (5,  "Retrieving RAG legal/industry context"),
    (6,  "Analyzing financial sentiment (FinBERT)"),
    (7,  "Running deep web intelligence research"),
    (8,  "Building corporate network graph"),
    (9,  "Scoring credit risk (rule-based scorecard)"),
    (10, "Running fraud/anomaly detection"),
    (11, "Generating risk factor explanations"),
    (12, "Generating Credit Appraisal Memo"),
]

TOTAL_STEPS = len(STEPS)


def _prune_locked(now: float) -> None:
    stale = [
        k for k, v in _store.items()
        if (v.get("completed_at") or v.get("started_at") or now) < (now - _TTL_SECONDS)
    ]
    for k in stale:
        _store.pop(k, None)


def init(request_id: str, company: str) -> None:
    now = time.time()
    with _lock:
        _prune_locked(now)
        _store[request_id] = {
            "request_id": request_id,
            "company": company,
            "status": "running",
            "current_step": 0,
            "total_steps": TOTAL_STEPS,
            "step_label": "Initialising pipeline...",
            "progress_pct": 0,
            "started_at": now,
            "completed_at": None,
            "error": None,
        }


def update(request_id: str, step: int) -> None:
    label = next((s[1] for s in STEPS if s[0] == step), f"Step {step}")
    pct = int((step / TOTAL_STEPS) * 100)
    with _lock:
        if request_id not in _store:
            return
        _store[request_id].update({
            "current_step": step,
            "total_steps": TOTAL_STEPS,
            "step_label": label,
            "progress_pct": pct,
        })


def complete(request_id: str) -> None:
    with _lock:
        if request_id not in _store:
            return
        _store[request_id].update({
            "status": "complete",
            "current_step": TOTAL_STEPS,
            "progress_pct": 100,
            "step_label": "Analysis complete",
            "completed_at": time.time(),
        })


def fail(request_id: str, error: str) -> None:
    with _lock:
        if request_id not in _store:
            return
        _store[request_id].update({
            "status": "failed",
            "error": error,
            "completed_at": time.time(),
        })


def get(request_id: str) -> Optional[Dict[str, Any]]:
    with _lock:
        state = _store.get(request_id)
        return dict(state) if state else None


def cleanup(request_id: str) -> None:
    with _lock:
        _store.pop(request_id, None)
