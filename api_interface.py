from typing import Dict, Any
from pipeline_engine import AIPipelineEngine
from utils.logger import get_logger

logger = get_logger(__name__)

# Initialize pipeline once to take advantage of caching between requests
try:
    pipeline = AIPipelineEngine()
except Exception as e:
    logger.error(f"Failed to initialize AIPipelineEngine: {e}")
    pipeline = None

def run_credit_analysis(document_path: str, company_name: str) -> Dict[str, Any]:
    """
    Interface function for FastAPI integration.
    Executes the full AI credit analysis pipeline and returns JSON-compatible output.
    """
    logger.info(f"[API] Received request for company: {company_name}, doc: {document_path}")
    
    if not pipeline:
        return {"error": "Pipeline engine failed to initialize."}
        
    try:
        result = pipeline.run_pipeline(document_path, company_name)
        return result
    except Exception as e:
        logger.error(f"[API] Interface failed during execution: {e}")
        return {
            "error": "Internal server error during credit analysis.", 
            "details": str(e),
            "status": "failed"
        }

if __name__ == "__main__":
    import json
    # A quick dry-run test
    res = run_credit_analysis("api_sample.pdf", "API Test Corp")
    print("\nAPI Response:")
    print(json.dumps({k: v for k, v in res.items() if k != 'cam_report'}, indent=2))
