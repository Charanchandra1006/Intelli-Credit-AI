import json
import logging
from typing import Dict, Any

from ai_models.nlp_models.deberta_classifier import DeBERTaClassifier

logger = logging.getLogger(__name__)

class ResearchEngine:
    def __init__(self):
        logger.info("Initializing Research Intelligence Agent...")
        self.deberta_classifier = DeBERTaClassifier()

    def investigate_company(self, company_name: str) -> Dict[str, Any]:
        """
        Investigate company online and process news through DeBERTa.
        """
        logger.info(f"Investigating company: {company_name}")
        
        # Simulated research findings
        research_findings = {
            "negative_news": 3,
            "litigation_cases": 1,
            "sector_outlook": "moderate risk",
            "retrieved_news": [
                "The company is facing a lawsuit over environmental compliance issues in the region.",
                "Revenue has increased by 15% this quarter.",
                "Regulators have opened a secondary probe into fraudulent representations."
            ]
        }
        
        # Phase 2: Process retrieved text with DeBERTa Model
        logger.info(f"Analyzing {len(research_findings['retrieved_news'])} news articles for Legal Risk via DeBERTa...")
        legal_scores = []
        litigation_flags = []
        
        for text in research_findings["retrieved_news"]:
            risk_result = self.deberta_classifier.classify_risk(text)
            legal_scores.append(risk_result["legal_risk_score"])
            if risk_result["litigation_detected"]:
                litigation_flags.append(True)
                
        # Aggregate scores
        research_findings["aggregate_legal_risk_score"] = float(sum(legal_scores) / len(legal_scores) if legal_scores else 0.0)
        research_findings["active_litigation_detected"] = bool(any(litigation_flags))
        
        return research_findings

if __name__ == "__main__":
    engine = ResearchEngine()
    result = engine.investigate_company("TechCorp Inc.")
    print(json.dumps(result, indent=2))
