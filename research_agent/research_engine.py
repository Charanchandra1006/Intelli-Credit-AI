import os
import logging
from typing import Dict, Any, List

from ai_models.nlp_models.deberta_classifier import DeBERTaClassifier
from ai_models.nlp_models.finbert_analysis import FinBERTAnalyzer

logger = logging.getLogger(__name__)


class ResearchEngine:
    def __init__(self, finbert_analyzer=None):
        logger.info("Initializing Web Intelligence Engine...")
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
        Web search via Tavily classified by DeBERTa (legal risk) and FinBERT (sentiment).
        Never scores placeholder text when Tavily is offline or returns no results.
        """
        logger.info(f"Conducting web investigation for company: {company_name}")

        articles: List[Dict[str, str]] = []
        seen_urls = set()

        queries = [
            f"{company_name} financial performance",
            f"{company_name} lawsuits or litigation",
            f"{company_name} regulatory investigation",
            f"{company_name} credit rating",
        ]

        if self.tavily_client:
            logger.info("Executing Tavily searches for web intelligence...")
            try:
                for q in queries:
                    response = self.tavily_client.search(
                        query=q, search_depth="advanced", max_results=3
                    )
                    for r in response.get("results", []):
                        content = (r.get("content") or "").strip()
                        url = (r.get("url") or "").strip()
                        dedup_key = url or content[:120]
                        if content and dedup_key not in seen_urls:
                            seen_urls.add(dedup_key)
                            articles.append({
                                "title": (r.get("title") or "").strip(),
                                "url": url,
                                "published_date": r.get("published_date") or "",
                                "snippet": content,
                            })
            except Exception as e:
                logger.warning(f"Tavily search failed: {e}. Marking web research unavailable.")
                articles = []

        if not articles:
            logger.info("Tavily unavailable or returned 0 results — skipping DeBERTa/FinBERT web scoring.")
            self._offline_research = True
            return {
                "external_intelligence": {
                    "research_available": False,
                    "status": "unavailable",
                    "negative_news_count": 0,
                    "litigation_cases": 0,
                    "sector_risk": "unknown",
                    "reputation_score": None,
                    "aggregate_legal_risk_score": None,
                    "top_news_sources": [],
                    "news_articles": [],
                }
            }

        self._offline_research = False
        logger.info(f"Analyzing {len(articles)} web sources via DeBERTa & FinBERT...")
        legal_scores = []
        litigation_flags = []
        negative_news_count = 0

        for art in articles:
            text = art["snippet"]
            risk_result = self.deberta_classifier.classify_risk(text)
            legal_scores.append(risk_result["legal_risk_score"])
            if risk_result["litigation_detected"]:
                litigation_flags.append(True)

            sentiment_res = self.finbert_analyzer.analyze_sentiment(text)
            if sentiment_res.get("financial_sentiment", {}).get("negative", 0) > 0.5:
                negative_news_count += 1

        aggregate_legal_risk = float(sum(legal_scores) / len(legal_scores)) if legal_scores else 0.0

        sector_risk = "low"
        if aggregate_legal_risk > 0.6:
            sector_risk = "high"
        elif aggregate_legal_risk > 0.3:
            sector_risk = "moderate"

        reputation_score = max(0.0, 100.0 - (negative_news_count * 10) - (len(litigation_flags) * 15))

        return {
            "external_intelligence": {
                "research_available": True,
                "status": "ok",
                "negative_news_count": negative_news_count,
                "litigation_cases": len(litigation_flags),
                "sector_risk": sector_risk,
                "reputation_score": reputation_score,
                "aggregate_legal_risk_score": round(aggregate_legal_risk, 3),
                "top_news_sources": [a["snippet"] for a in articles[:5]],
                "news_articles": articles[:8],
            }
        }
