"""
FinBERT Sentiment Analyzer — GPU/CPU adaptive.
Uses centralized DEVICE from utils/device.py.
Runs inference under torch.no_grad() to reduce memory usage.
"""
import logging
from typing import Dict

logger = logging.getLogger(__name__)


class FinBERTAnalyzer:
    def __init__(self):
        logger.info("Initializing FinBERT Sentiment Analyzer...")
        self.model_loaded = False
        self.nlp = None

        try:
            import torch
            from transformers import pipeline
            from utils.device import DEVICE

            # Map torch.device to HuggingFace pipeline device index
            # pipeline() expects: -1 (CPU), 0 (cuda:0), 1 (cuda:1), etc.
            if DEVICE is not None and DEVICE.type == "cuda":
                device_id = DEVICE.index if DEVICE.index is not None else 0
            else:
                device_id = -1  # CPU

            logger.info(f"Loading FinBERT on device: {DEVICE} (device_id={device_id})")

            self.nlp = pipeline(
                "text-classification",
                model="ProsusAI/finbert",
                device=device_id,
                top_k=None
            )
            self.model_loaded = True
            logger.info(f"FinBERT loaded successfully on {'GPU' if device_id >= 0 else 'CPU'}.")

        except Exception as e:
            logger.warning(f"Failed to load FinBERT: {e}. Will return neutral sentiment.")

    def analyze_sentiment(self, text: str) -> Dict[str, Dict[str, float]]:
        """
        Analyze financial sentiment from text.
        Runs under torch.no_grad() for memory efficiency.
        """
        if not self.model_loaded or not self.nlp:
            return {"financial_sentiment": {"positive": 0.33, "negative": 0.33, "neutral": 0.34}}

        try:
            import torch
            truncated = text[:512]

            with torch.no_grad():
                results = self.nlp(truncated, top_k=None)

            sentiment_scores = {"positive": 0.0, "negative": 0.0, "neutral": 0.0}
            for res in results:
                label = res["label"].lower()
                if label in sentiment_scores:
                    sentiment_scores[label] = round(float(res["score"]), 4)

            return {"financial_sentiment": sentiment_scores}

        except Exception as e:
            logger.error(f"FinBERT inference error: {e}")
            return {"financial_sentiment": {"positive": 0.0, "negative": 0.0, "neutral": 1.0}}
