import logging
from typing import Dict

logger = logging.getLogger(__name__)

class FinBERTAnalyzer:
    def __init__(self):
        logger.info("Initializing FinBERT Analyzer...")
        self.model_loaded = False
        try:
            from transformers import pipeline
            self.nlp = pipeline("text-classification", model="ProsusAI/finbert")
            self.model_loaded = True
            logger.info("FinBERT model loaded successfully.")
        except Exception as e:
            logger.warning(f"Failed to load FinBERT model (falling back to mock): {e}")

    def analyze_sentiment(self, text: str) -> Dict[str, Dict[str, float]]:
        """
        Analyze financial sentiment from extracted financial text.
        """
        if not self.model_loaded:
            return {
                "financial_sentiment": {
                    "positive": 0.6,
                    "negative": 0.1,
                    "neutral": 0.3
                }
            }
        
        try:
            truncated = text[:512]
            results = self.nlp(truncated, top_k=None)
            
            sentiment_scores = {"positive": 0.0, "negative": 0.0, "neutral": 0.0}
            for res in results:
                label = res['label'].lower()
                sentiment_scores[label] = float(res['score'])
                
            return {
                "financial_sentiment": sentiment_scores
            }
        except Exception as e:
            logger.error(f"Error during FinBERT analysis: {e}")
            return {
                "financial_sentiment": {
                    "positive": 0.0,
                    "negative": 0.0,
                    "neutral": 1.0
                }
            }
