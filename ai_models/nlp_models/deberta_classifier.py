"""
DeBERTa Legal Risk Classifier — GPU/CPU adaptive.
Uses centralized DEVICE from utils/device.py.
Zero-shot NLI classification with calibrated litigation thresholds.
Runs inference under torch.no_grad() for memory efficiency.
"""
import logging
from typing import Dict, Union

logger = logging.getLogger(__name__)


class DeBERTaClassifier:
    def __init__(self):
        logger.info("Initializing DeBERTa Legal Risk Classifier...")
        self.model_loaded = False
        self.classifier = None

        try:
            import torch
            from transformers import pipeline
            from utils.device import DEVICE

            # Map torch.device → HuggingFace pipeline device integer
            if DEVICE is not None and DEVICE.type == "cuda":
                device_id = DEVICE.index if DEVICE.index is not None else 0
            else:
                device_id = -1  # CPU

            logger.info(f"Loading DeBERTa on device: {DEVICE} (device_id={device_id})")

            self.classifier = pipeline(
                "zero-shot-classification",
                model="cross-encoder/nli-deberta-v3-base",
                device=device_id
            )
            self.model_loaded = True
            logger.info(f"DeBERTa loaded successfully on {'GPU' if device_id >= 0 else 'CPU'}.")

        except Exception as e:
            logger.warning(f"Failed to load DeBERTa: {e}. Litigation detection disabled.")

    def classify_risk(self, text: str) -> Dict[str, Union[float, bool]]:
        """
        Classify legal and regulatory risk using DeBERTa NLI (zero-shot).
        Runs under torch.no_grad() for memory efficiency.
        Returns:
          legal_risk_score: 0.0 – 1.0
          litigation_detected: True only when score clearly exceeds 0.65 threshold
        """
        if not self.model_loaded or not self.classifier:
            return {"legal_risk_score": 0.1, "litigation_detected": False}

        try:
            import torch
            trunc_text = text[:512]

            # Mutually exclusive labels — scores sum to ~1.0 for proper calibration
            labels = [
                "litigation or legal dispute",
                "regulatory violation",
                "normal business operations"
            ]

            with torch.no_grad():
                res = self.classifier(trunc_text, labels)

            scores = dict(zip(res["labels"], res["scores"]))

            # Weighted risk: litigation is higher weight than regulatory violation
            risk_score = float(
                scores.get("litigation or legal dispute", 0.0) * 0.6 +
                scores.get("regulatory violation", 0.0) * 0.4
            )

            # Raise threshold to 0.65 to prevent false positives on neutral text
            litigation_detected = risk_score > 0.65

            logger.debug(
                f"DeBERTa scores: {scores} → risk={risk_score:.3f}, litigation={litigation_detected}"
            )

            return {
                "legal_risk_score": round(risk_score, 3),
                "litigation_detected": litigation_detected
            }

        except Exception as e:
            logger.error(f"DeBERTa classification error: {e}")
            return {"legal_risk_score": 0.0, "litigation_detected": False}
