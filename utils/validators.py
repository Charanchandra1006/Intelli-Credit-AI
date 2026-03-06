from typing import Dict, Any

def validate_pipeline_output(output: Dict[str, Any]) -> bool:
    """
    Validates that the pipeline output contains all the required standard fields.
    Updated for Phase 6.
    """
    required_keys = {
        "financial_data",
        "financial_sentiment",
        "research_results",
        "legal_risk_score",
        "risk_score",
        "default_probability",
        "fraud_risk",
        "top_risk_factors",
        "cam_report"
    }
    
    missing_keys = required_keys - set(output.keys())
    if missing_keys:
        raise ValueError(f"Output schema validation failed. Missing keys: {missing_keys}")
    
    return True
