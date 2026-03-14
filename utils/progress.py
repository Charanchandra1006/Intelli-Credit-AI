"""
utils/progress.py — In-memory real-time pipeline progress tracker.
Each analysis request gets a unique request_id.
Pipeline steps call update() as they complete.
Frontend polls GET /progress/{request_id} every 1.5s.
"""
import time
from typing import Dict, Any, Optional

# Global store: request_id → progress state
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
    (9,  "Scoring credit risk (ML model)"),
    (10, "Running fraud/anomaly detection"),
    (11, "Generating SHAP risk explanations"),
    (12, "Generating Credit Appraisal Memo"),
]

TOTAL_STEPS = len(STEPS)


def init(request_id: str, company: str) -> None:
    _store[request_id] = {
        "request_id": request_id,
        "company": company,
        "status": "running",
        "current_step": 0,
        "total_steps": TOTAL_STEPS,
        "step_label": "Initialising pipeline...",
        "progress_pct": 0,
        "started_at": time.time(),
        "completed_at": None,
        "error": None,
    }


def update(request_id: str, step: int) -> None:
    if request_id not in _store:
        return
    label = next((s[1] for s in STEPS if s[0] == step), f"Step {step}")
    pct = int((step / TOTAL_STEPS) * 100)
    _store[request_id].update({
        "current_step": step,
        "total_steps": TOTAL_STEPS,
        "step_label": label,
        "progress_pct": pct,
    })


def complete(request_id: str) -> None:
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
    if request_id not in _store:
        return
    _store[request_id].update({
        "status": "failed",
        "error": error,
        "completed_at": time.time(),
    })


def get(request_id: str) -> Optional[Dict[str, Any]]:
    return _store.get(request_id)


def cleanup(request_id: str) -> None:
    _store.pop(request_id, None)
