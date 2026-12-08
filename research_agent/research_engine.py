import os
import re
import logging
from typing import Dict, Any, List, Optional

from ai_models.nlp_models.deberta_classifier import DeBERTaClassifier
from ai_models.nlp_models.finbert_analysis import FinBERTAnalyzer

logger = logging.getLogger(__name__)

FORUM_PATTERNS = [
    ("NCLAT", r"\bnclat\b"),
    ("NCLT", r"\bnclt\b"),
    ("DRT", r"\bdrt\b|debt recovery tribunal"),
    ("Supreme Court", r"supreme court"),
    ("High Court", r"high court"),
    ("eCourts", r"\becourts\b"),
    ("SEBI", r"\bsebi\b"),
    ("RBI", r"\brbi\b|reserve bank"),
    ("SFIO", r"\bsfio\b"),
    ("ED", r"enforcement directorate|\bed\b"),
    ("MCA", r"\bmca\b|ministry of corporate affairs"),
    ("CRISIL", r"\bcrisil\b"),
    ("ICRA", r"\bicra\b"),
    ("CARE Ratings", r"\bcare ratings\b|\bcareratings\b"),
    ("India Ratings", r"india ratings"),
]

HIGH_SEVERITY_KWS = (
    "insolvency", "cirp", "nclt", "wilful defaulter", "fraud", "arrest",
    "sfio", "enforcement directorate", "disqualified", "downgrade", "default",
    "moratorium", "liquidation", "sarfaesi", "criminal",
)


def _detect_forum(text_lower: str) -> Optional[str]:
    for label, pat in FORUM_PATTERNS:
        if re.search(pat, text_lower):
            return label
    return None


def _person_match_in_text(person_name: str, text_lower: str) -> bool:
    tokens = [t.lower() for t in re.split(r"\s+", person_name.strip()) if len(t) > 1]
    if not tokens:
        return False
    if person_name.lower() in text_lower:
        return True
    # Require first + last name both present when full substring differs slightly (middle initial, etc.)
    return len(tokens) >= 2 and tokens[0] in text_lower and tokens[-1] in text_lower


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

    def _prioritize_people(
        self,
        directors: Optional[List[Dict[str, Any]]] = None,
        promoters: Optional[List[Dict[str, Any]]] = None,
        limit: int = 4,
    ) -> List[Dict[str, Any]]:
        candidates: List[Dict[str, Any]] = []
        seen_names = set()

        def _score_role(desig: str) -> int:
            d = (desig or "").lower()
            if any(k in d for k in ("chair", "managing", "md", "ceo", "founder", "promoter")):
                return 0
            if any(k in d for k in ("cfo", "whole-time", "executive")):
                return 1
            return 2

        for d in directors or []:
            name = (d.get("name") or "").strip()
            if not name or name.lower() in seen_names or len(name.split()) < 2:
                continue
            seen_names.add(name.lower())
            candidates.append({
                "name": name,
                "din": d.get("din"),
                "designation": d.get("designation") or "Director",
                "_rank": _score_role(d.get("designation") or ""),
            })

        for p in promoters or []:
            if p.get("type") == "entity":
                continue
            name = (p.get("name") or "").strip()
            if not name or name.lower() in seen_names or len(name.split()) < 2:
                continue
            seen_names.add(name.lower())
            candidates.append({
                "name": name,
                "din": p.get("din_or_cin") if p.get("din_or_cin") and len(str(p.get("din_or_cin"))) == 8 else None,
                "designation": "Promoter",
                "_rank": 0,
            })

        candidates.sort(key=lambda x: x["_rank"])
        for c in candidates:
            c.pop("_rank", None)
        return candidates[:limit]

    def investigate_company(
        self,
        company_name: str,
        cin: Optional[str] = None,
        location: Optional[str] = None,
        directors: Optional[List[Dict[str, Any]]] = None,
        promoters: Optional[List[Dict[str, Any]]] = None,
        subsidiaries: Optional[List[Dict[str, Any]]] = None,
    ) -> Dict[str, Any]:
        """
        Targeted tribunal, regulatory, credit-rating, adverse-media & director screening via Tavily,
        classified by DeBERTa (legal risk) and FinBERT (sentiment).
        Disambiguates queries with CIN/city for companies and company/DIN for directors.
        Never scores placeholder text when Tavily is offline or returns no results.
        """
        city = location.split(",")[0].strip() if location else ""
        anchor = (
            f'"{company_name}" "{cin}"'
            if cin
            else (f'"{company_name}" "{city}"' if city and city.lower() != "unknown" else f'"{company_name}"')
        )
        logger.info(f"Conducting web investigation for entity: {anchor}")

        articles: List[Dict[str, Any]] = []
        seen_urls = set()

        queries = [
            ("tribunal", f"{anchor} NCLT OR DRT OR eCourts OR insolvency OR SARFAESI OR arbitration"),
            ("regulatory", f"{anchor} SEBI OR RBI OR SFIO OR ED OR penalty OR default OR fraud"),
            ("rating", f'{anchor} CRISIL OR ICRA OR CARE OR "India Ratings" rating'),
            ("news", f"{anchor} financial performance OR debt OR lawsuit"),
        ]

        core_tokens = [
            t.lower()
            for t in re.split(r"\W+", company_name)
            if len(t) > 2 and t.lower() not in {"ltd", "limited", "pvt", "private", "inc", "corp"}
        ]
        key_people = self._prioritize_people(directors, promoters, limit=4)
        screened_names = [p["name"] for p in key_people]

        if self.tavily_client:
            logger.info("Executing Tavily searches for company, tribunals, ratings & key directors...")
            try:
                for q_kind, q in queries:
                    response = self.tavily_client.search(
                        query=q, search_depth="advanced", max_results=3
                    )
                    for r in response.get("results", []):
                        content = (r.get("content") or "").strip()
                        title = (r.get("title") or "").strip()
                        url = (r.get("url") or "").strip()
                        dedup_key = url or content[:120]
                        if not content or dedup_key in seen_urls:
                            continue
                        hay = f"{title} {content}".lower()
                        if cin and cin.lower() in hay:
                            match_conf = 1.0
                        elif core_tokens and any(tok in hay for tok in core_tokens):
                            match_conf = 0.85
                        else:
                            continue
                        seen_urls.add(dedup_key)
                        articles.append({
                            "title": title,
                            "url": url,
                            "published_date": r.get("published_date") or "",
                            "snippet": content,
                            "entity_match_confidence": match_conf,
                            "entity_type": "company",
                            "entity_name": company_name,
                            "entity_din": None,
                            "query_kind": q_kind,
                        })

                # Disambiguated screening of Chairman / MD / Promoters
                for person in key_people:
                    p_name = person["name"]
                    p_din = person.get("din")
                    person_anchor = f'"{p_name}" ("{company_name}" OR "{p_din}")' if p_din else f'"{p_name}" "{company_name}"'
                    pq = f"{person_anchor} (fraud OR NCLT OR SEBI OR disqualified OR arrest OR default OR court)"
                    response = self.tavily_client.search(
                        query=pq, search_depth="basic", max_results=2
                    )
                    for r in response.get("results", []):
                        content = (r.get("content") or "").strip()
                        title = (r.get("title") or "").strip()
                        url = (r.get("url") or "").strip()
                        dedup_key = url or content[:120]
                        if not content or dedup_key in seen_urls:
                            continue
                        hay = f"{title} {content}".lower()
                        if not _person_match_in_text(p_name, hay):
                            continue
                        if p_din and str(p_din) in hay:
                            match_conf = 1.0
                        elif core_tokens and any(tok in hay for tok in core_tokens):
                            match_conf = 0.85
                        else:
                            # Reject name collisions unrelated to the borrower or DIN
                            continue
                        seen_urls.add(dedup_key)
                        articles.append({
                            "title": title,
                            "url": url,
                            "published_date": r.get("published_date") or "",
                            "snippet": content,
                            "entity_match_confidence": match_conf,
                            "entity_type": "person",
                            "entity_name": p_name,
                            "entity_din": p_din,
                            "query_kind": "director",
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
                    "tribunal_and_regulatory_hits": [],
                    "rating_agency_mentions": [],
                    "director_screening": {
                        "screened_count": len(screened_names),
                        "screened_directors": screened_names,
                        "flagged_directors": [],
                        "clean_directors": [],
                        "director_findings": [],
                    },
                }
            }

        self._offline_research = False
        logger.info(f"Analyzing {len(articles)} web sources via DeBERTa & FinBERT...")
        legal_scores: List[float] = []
        litigation_flags: List[bool] = []
        negative_news_count = 0
        tribunal_and_regulatory_hits: List[Dict[str, Any]] = []
        rating_agency_mentions: List[Dict[str, Any]] = []
        director_findings: List[Dict[str, Any]] = []
        flagged_director_names = set()

        for art in articles:
            text = art["snippet"]
            hay = f"{art.get('title', '')} {text}".lower()
            forum = _detect_forum(hay)

            if self.deberta_classifier is not None:
                risk_result = self.deberta_classifier.classify_risk(text)
            else:
                lit = bool(re.search(r"\b(nclt|drt|lawsuit|litigation|court|fraud|penalty|default|sebi|disqualified)\b", hay))
                risk_result = {"legal_risk_score": 0.75 if lit else 0.15, "litigation_detected": lit}

            if self.finbert_analyzer is not None:
                sentiment_res = self.finbert_analyzer.analyze_sentiment(text)
            else:
                neg_kw = bool(re.search(r"\b(fraud|default|penalty|lawsuit|downgrade|loss|arrest|disqualified)\b", hay))
                sentiment_res = {"financial_sentiment": {"negative": 0.7 if neg_kw else 0.1}}

            legal_score = float(risk_result.get("legal_risk_score", 0.0))
            lit_detected = bool(risk_result.get("litigation_detected", False))
            neg_score = float(sentiment_res.get("financial_sentiment", {}).get("negative", 0.0))

            legal_scores.append(legal_score)
            if lit_detected:
                litigation_flags.append(True)
            if neg_score > 0.5:
                negative_news_count += 1

            adverse_dir_kw = bool(re.search(
                r"\b(disqualified|fraud|arrest|arrested|penalty|defaulter|defaulted|sebi|nclt|nclat|drt|sfio|lawsuit|prosecution|prosecuted|convicted|insolvency|show cause|chargesheet|indicted|money laundering)\b",
                hay,
            ))
            is_adverse_director = art.get("entity_type") == "person" and (lit_detected or adverse_dir_kw)
            if is_adverse_director:
                category = "director_adverse"
            elif art.get("query_kind") == "director":
                category = "director_mention"
            elif forum in ("NCLT", "NCLAT", "DRT", "Supreme Court", "High Court", "eCourts") or lit_detected:
                category = "tribunal_litigation"
            elif forum in ("SEBI", "RBI", "SFIO", "ED", "MCA") or any(k in hay for k in ("show cause", "penalty", "wilful defaulter", "enforcement")):
                category = "regulatory_action"
            elif forum in ("CRISIL", "ICRA", "CARE Ratings", "India Ratings") or art.get("query_kind") == "rating":
                category = "credit_rating"
            elif neg_score > 0.5:
                category = "adverse_media"
            else:
                category = "general_news"

            if legal_score >= 0.7 or any(k in hay for k in HIGH_SEVERITY_KWS):
                severity = "HIGH"
            elif legal_score >= 0.35 or neg_score > 0.5:
                severity = "MEDIUM"
            else:
                severity = "LOW"

            art["forum"] = forum
            art["category"] = category
            art["severity"] = severity
            art["legal_risk_score"] = round(legal_score, 3)

            if category in ("tribunal_litigation", "regulatory_action"):
                tribunal_and_regulatory_hits.append(art)
            if category == "credit_rating":
                rating_agency_mentions.append(art)
            if category == "director_adverse":
                director_findings.append(art)
                if art.get("entity_name"):
                    flagged_director_names.add(art["entity_name"])

        aggregate_legal_risk = float(sum(legal_scores) / len(legal_scores)) if legal_scores else 0.0

        sector_risk = "low"
        if aggregate_legal_risk > 0.6 or len(director_findings) > 0:
            sector_risk = "high"
        elif aggregate_legal_risk > 0.3:
            sector_risk = "moderate"

        reputation_score = max(
            0.0,
            100.0 - (negative_news_count * 10) - (len(litigation_flags) * 15) - (len(director_findings) * 15),
        )

        clean_directors = [n for n in screened_names if n not in flagged_director_names]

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
                "news_articles": articles[:12],
                "tribunal_and_regulatory_hits": tribunal_and_regulatory_hits,
                "rating_agency_mentions": rating_agency_mentions,
                "director_screening": {
                    "screened_count": len(screened_names),
                    "screened_directors": screened_names,
                    "flagged_directors": sorted(flagged_director_names),
                    "clean_directors": clean_directors,
                    "director_findings": director_findings,
                },
            }
        }
