import logging
from typing import Dict, Union

logger = logging.getLogger(__name__)

class DeBERTaClassifier:
    def __init__(self):
        logger.info("Initializing DeBERTa Legal Risk Classifier...")
        self.model_loaded = False
        try:
            from transformers import pipeline
            self.classifier = pipeline("zero-shot-classification", model="cross-encoder/nli-deberta-v3-base")
            self.model_loaded = True
            logger.info("DeBERTa model loaded successfully.")
        except Exception as e:
            logger.warning(f"Failed to load DeBERTa model (falling back to mock): {e}")

    def classify_risk(self, text: str) -> Dict[str, Union[float, bool]]:
        """
        Classify legal and regulatory risk signals in text.
        """
        if not self.model_loaded:
            return {
                "legal_risk_score": 0.35,
                "litigation_detected": False
            }
            
        try:
            trunc_text = text[:512]
            labels = ["litigation", "legal risk", "compliant"]
            res = self.classifier(trunc_text, labels)
            
            scores = dict(zip(res['labels'], res['scores']))
            risk_score = float(scores.get("legal risk", 0.0) + scores.get("litigation", 0.0))
            
            return {
                "legal_risk_score": round(risk_score, 2),
                "litigation_detected": bool(risk_score > 0.5)
            }
        except Exception as e:
            logger.error(f"Error during DeBERTa classification: {e}")
            return {
                "legal_risk_score": 0.0,
                "litigation_detected": False
            }
