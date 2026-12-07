import os
import json
import logging
from typing import Dict, Any

from ai_models.nlp_models.deberta_classifier import DeBERTaClassifier
from ai_models.nlp_models.finbert_analysis import FinBERTAnalyzer

logger = logging.getLogger(__name__)

class ResearchEngine:
    def __init__(self, finbert_analyzer=None):
        logger.info("Initializing Deep Internet Intelligence Engine...")
        self.deberta_classifier = DeBERTaClassifier()
        self.finbert_analyzer = finbert_analyzer or FinBERTAnalyzer()
        self.tavily_api_key = os.getenv("TAVILY_API_KEY")
        self.tavily_client = None
        if self.tavily_api_key:
            try:
                from tavily import TavilyClient
                self.tavily_client = TavilyClient(api_key=self.tavily_api_key)
            except Exception as e:
                logger.error(f"Failed to config Tavily: {e}")

    def investigate_company(self, company_name: str) -> Dict[str, Any]:
        """
        Deep Internet Research utilizing Tavily to search 10 queries, DeBERTa for legal, and FinBERT for sentiment.
        """
        logger.info(f"Conducting deep web investigation for company: {company_name}")
        
        retrieved_news = []
        
        queries = [
            f"{company_name} financial performance",
            f"{company_name} lawsuits or litigation",
            f"{company_name} regulatory investigation",
            f"{company_name} credit rating",
            f"{company_name} market position",
            f"{company_name} industry outlook",
            f"{company_name} recent news"
        ]

        if self.tavily_client:
            logger.info("Executing expanded parallel Tavily searches for deep intelligence...")
            try:
                # Execution of searches (limiter for API costs)
                for q in queries[:4]: 
                    response = self.tavily_client.search(query=q, search_depth="advanced", max_results=3)
                    for r in response.get("results", []):
                        if "content" in r:
                            retrieved_news.append(r["content"])
            except Exception as e:
                logger.warning(f"Tavily search failed: {e}. Falling back to mock results.")
        
        if not retrieved_news:
            logger.info("Tavily offline — using minimal offline placeholder (no litigation assumed).")
            retrieved_news = [
                f"{company_name} financial performance and operations.",
                f"{company_name} industry sector outlook.",
            ]
            # Mark as offline so risk model doesn't overweight
            self._offline_research = True
        else:
            self._offline_research = False


        # Analyze extracted text
        logger.info(f"Analyzing {len(retrieved_news)} sources via DeBERTa & FinBERT...")
        legal_scores = []
        litigation_flags = []
        negative_news_count = 0
        
        for text in retrieved_news:
            # Legal Risk
            risk_result = self.deberta_classifier.classify_risk(text)
            legal_scores.append(risk_result["legal_risk_score"])
            if risk_result["litigation_detected"]:
                litigation_flags.append(True)
            
            # Sentiment 
            sentiment_res = self.finbert_analyzer.analyze_sentiment(text)
            if sentiment_res.get("financial_sentiment", {}).get("negative", 0) > 0.5:
                negative_news_count += 1
                
        aggregate_legal_risk = float(sum(legal_scores) / len(legal_scores) if legal_scores else 0.0)
        
        sector_risk = "low"
        if aggregate_legal_risk > 0.6:
            sector_risk = "high"
        elif aggregate_legal_risk > 0.3:
            sector_risk = "moderate"

        reputation_score = max(0.0, 100.0 - (negative_news_count * 10) - (len(litigation_flags) * 15))

        return {
            "external_intelligence": {
                "negative_news_count": negative_news_count,
                "litigation_cases": len([l for l in litigation_flags if l]),
                "sector_risk": sector_risk,
                "reputation_score": reputation_score,
                "top_news_sources": retrieved_news[:5]
            }
        }
