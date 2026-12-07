"""
api_interface.py — Singleton pipeline wrapper.
Initializes the AIPipelineEngine once at startup for model/cache reuse.
Exposes run_credit_analysis() for both /analyze-company and /analyze-caf endpoints.
"""
from typing import Dict, Any, Optional, List
from pipeline_engine import AIPipelineEngine
from utils.logger import get_logger
import utils.progress as prog

logger = get_logger(__name__)

# ── Singleton engine — models loaded once, caches persist across requests ──
try:
    pipeline = AIPipelineEngine()
    logger.info("AIPipelineEngine initialized successfully.")
except Exception as e:
    logger.error(f"CRITICAL: AIPipelineEngine failed to initialize: {e}", exc_info=True)
    pipeline = None


def run_credit_analysis(
    document_path: str,
    company_name: str,
    request_id: str = "",
    # Optional CAF signals — passed from /analyze-caf
    caf_data: Optional[Dict[str, Any]] = None,
    reconciliation: Optional[Dict[str, Any]] = None,
    affordability: Optional[Dict[str, Any]] = None,
    caf_decision: Optional[Dict[str, Any]] = None,
    # Optional structured & due diligence inputs
    field_notes: str = "",
    gst_data: Optional[Dict[str, Any]] = None,
    bank_data: Optional[Dict[str, Any]] = None,
    transactions: Optional[List[Dict[str, Any]]] = None,
) -> Dict[str, Any]:
    """
    Execute the full 12-step underwriting pipeline.

    In PDF-only mode (from /analyze-company):
        caf_data, reconciliation, affordability, caf_decision are None.

    In CAF mode (from /analyze-caf):
        All four dicts are populated and injected into risk + fraud models.
    """
    logger.info(f"[API] Company={company_name}  doc={document_path}  caf={'yes' if caf_data else 'no'}")

    if not pipeline:
        msg = "Pipeline engine failed to initialize. Check server logs for details."
        prog.fail(request_id, msg)
        return {"status": "error", "message": msg}

    try:
        return pipeline.run_pipeline(
            document_path=document_path,
            company_name=company_name,
            request_id=request_id,
            caf_data=caf_data,
            reconciliation=reconciliation,
            affordability=affordability,
            caf_decision=caf_decision,
            field_notes=field_notes,
            gst_data=gst_data,
            bank_data=bank_data,
            transactions=transactions,
        )
    except Exception as e:
        logger.error(f"[API] Unexpected error: {e}", exc_info=True)
        prog.fail(request_id, str(e))
        return {
            "status": "error",
            "message": "An unexpected error occurred during credit analysis.",
            "detail": str(e),
        }
