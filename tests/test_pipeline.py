import json
import os
import sys

PROJECT_ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
if PROJECT_ROOT not in sys.path:
    sys.path.insert(0, PROJECT_ROOT)

from api_interface import run_credit_analysis
from utils.logger import get_logger

logger = get_logger(__name__)

def run_tests():
    logger.info("=========================================")
    logger.info("   STARTING END-TO-END PIPELINE TEST     ")
    logger.info("=========================================")
    
    document_path = os.path.join(PROJECT_ROOT, "sample_docs", "fy24-annual-report-kinara-capital.pdf")
    company_name = "Kinara Capital"
    
    logger.info("1. Running full end-to-end credit analysis...")
    result = run_credit_analysis(document_path, company_name)
    
    if result.get("status") in ("error", "failed"):
        logger.error(f"Pipeline Test Failed! Error: {result.get('message') or result.get('error')}")
        return
    
    logger.info("2. Validating output components exist...")
    
    # Check Phase schema
    assert "financial_sentiment" in result, "FinBERT output missing"
    assert "legal_risk_score" in result, "DeBERTa output missing"
    assert "cam_report" in result, "Gemini CAM output missing"
    assert "financial_data" in result
    assert "research_results" in result
    
    logger.info("All components are successfully populated and mapped to schema constraints!")
    
    logger.info("\n=========================================")
    logger.info("      FINAL JSON STRUCTURE DUMP          ")
    logger.info("=========================================")
    
    display_result = result.copy()
    if 'cam_report' in display_result and len(display_result['cam_report']) > 150:
        display_result['cam_report'] = display_result['cam_report'][:150] + "\n... [CAM Report Content Omitted for Terminal Readability]"
        
    print(json.dumps(display_result, indent=2))
    
    logger.info("\nTest Pipeline Completed Successfully.")

if __name__ == "__main__":
    run_tests()
