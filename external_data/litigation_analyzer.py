"""Structured Legal, Tribunal & Director Litigation Analyzer."""
import re
from typing import Any, Dict, List, Optional

LITIGATION_PAT = re.compile(
    r"\b(litigation|lawsuit|tribunal|nclt|nclat|drt|ecourts|arbitration|penalty|show cause|sebi|sfio|sarfaesi|insolvency|winding up|tax demand)\b",
    re.IGNORECASE,
)


class LitigationAnalyzer:
    def analyze(
        self,
        company_name: str,
        directors: Optional[List[Dict[str, Any]]] = None,
        external_intelligence: Optional[Dict[str, Any]] = None,
        retrieved_chunks: Optional[List[Dict[str, Any]]] = None,
        pdf_disclosures: Optional[Dict[str, Any]] = None,
    ) -> Dict[str, Any]:
        intel = external_intelligence or {}
        chunks = retrieved_chunks or []
        disclosures = pdf_disclosures or {}

        web_available = bool(intel.get("research_available", False))
        web_cases = int(intel.get("litigation_cases") or 0) if web_available else 0
        sector_risk = str(intel.get("sector_risk") or "unknown").lower() if web_available else "unknown"

        tribunal_hits = intel.get("tribunal_and_regulatory_hits") or []
        dir_screen = intel.get("director_screening") or {}
        director_findings = dir_screen.get("director_findings") or []

        company_cases: List[Dict[str, Any]] = []
        regulatory_actions: List[Dict[str, Any]] = []
        for hit in tribunal_hits:
            entry = {
                "title": hit.get("title") or "",
                "forum": hit.get("forum") or "Court / Tribunal",
                "severity": hit.get("severity") or "MEDIUM",
                "confidence": hit.get("entity_match_confidence") or 0.85,
                "url": hit.get("url") or "",
                "published_date": hit.get("published_date") or "",
                "snippet": (hit.get("snippet") or "")[:300],
                "category": hit.get("category") or "tribunal_litigation",
            }
            if entry["category"] == "regulatory_action":
                regulatory_actions.append(entry)
            else:
                company_cases.append(entry)

        director_cases = [
            {
                "director_name": df.get("entity_name") or "Unknown",
                "din": df.get("entity_din"),
                "forum": df.get("forum") or "Public / Legal Record",
                "severity": df.get("severity") or "MEDIUM",
                "confidence": df.get("entity_match_confidence") or 0.85,
                "title": df.get("title") or "",
                "url": df.get("url") or "",
                "published_date": df.get("published_date") or "",
                "snippet": (df.get("snippet") or "")[:300],
            }
            for df in director_findings
        ]

        pdf_disclosure_snippets: List[Dict[str, Any]] = []
        for ch in chunks:
            txt = str(ch.get("chunk_text", "")).strip()
            m = LITIGATION_PAT.search(txt)
            if m:
                start = max(0, m.start() - 60)
                end = min(len(txt), m.end() + 180)
                pdf_disclosure_snippets.append({
                    "keyword": m.group(1),
                    "excerpt": txt[start:end].replace("\n", " ").strip(),
                    "page": ch.get("page_number"),
                })

        pdf_litigation_mentions = len(pdf_disclosure_snippets)

        if not web_available and not chunks and not directors:
            return {
                "available": False,
                "litigation_cases": 0,
                "pdf_disclosures": 0,
                "litigation_risk": "UNAVAILABLE",
                "company_cases": [],
                "regulatory_actions": [],
                "director_cases": [],
                "pdf_disclosure_excerpts": [],
                "director_screening": dir_screen,
            }

        high_hits = sum(
            1
            for item in (company_cases + regulatory_actions + director_cases)
            if item.get("severity") == "HIGH"
        )
        total_web_hits = max(web_cases, len(company_cases) + len(regulatory_actions) + len(director_cases))

        if (
            high_hits > 0
            or total_web_hits >= 3
            or len(director_cases) > 0
            or sector_risk == "high"
            or disclosures.get("going_concern_uncertainty")
        ):
            risk = "HIGH"
        elif total_web_hits > 0 or pdf_litigation_mentions > 0 or sector_risk == "moderate":
            risk = "MODERATE"
        else:
            risk = "LOW"

        return {
            "available": True,
            "litigation_cases": total_web_hits,
            "pdf_disclosures": pdf_litigation_mentions,
            "litigation_risk": risk,
            "company_cases": company_cases[:8],
            "regulatory_actions": regulatory_actions[:8],
            "director_cases": director_cases[:8],
            "pdf_disclosure_excerpts": pdf_disclosure_snippets[:6],
            "director_screening": dir_screen,
        }
