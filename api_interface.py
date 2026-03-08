"""
API Interface — thin wrapper around the pipeline engine.
Initializes the engine once at module load for request caching.
"""
from typing import Dict, Any
from pipeline_engine import AIPipelineEngine
from utils.logger import get_logger

logger = get_logger(__name__)

try:
    pipeline = AIPipelineEngine()
    logger.info("AIPipelineEngine initialized successfully.")
except Exception as e:
    logger.error(f"CRITICAL: AIPipelineEngine failed to initialize: {e}")
    pipeline = None


def run_credit_analysis(document_path: str, company_name: str) -> Dict[str, Any]:
    logger.info(f"[API] Request for company: {company_name}, doc: {document_path}")

    if not pipeline:
        return {
            "status": "failed",
            "error": "Pipeline engine failed to initialize. Check logs for details."
        }

    try:
        return pipeline.run_pipeline(document_path, company_name)
    except Exception as e:
        logger.error(f"[API] Pipeline execution error: {e}", exc_info=True)
        return {"status": "failed", "error": str(e)}
