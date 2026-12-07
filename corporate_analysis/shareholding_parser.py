"""Shareholding pattern extractor from PDF annual report text (zero fabricated values)."""
import os
import re
from typing import Dict, Any, Optional

try:
    import fitz
except ImportError:
    fitz = None


class ShareholdingParser:
    def parse(self, source: str) -> Dict[str, Any]:
        """Extract promoter/institutional/pledged shareholding % from PDF or text if disclosed."""
        text = self._load_text(source)
        if not text:
            return self._unavailable()

        promoter = self._extract_pct(
            text,
            [
                r"promoters?\s*(?:and\s+promoter\s+group)?[^.\n%]{0,40}?(\d{1,3}(?:\.\d{1,2})?)\s*%",
                r"shareholding\s+of\s+promoter[^.\n%]{0,40}?(\d{1,3}(?:\.\d{1,2})?)\s*%",
            ],
        )
        institutional = self._extract_pct(
            text,
            [
                r"(?:institutional|fii|fpi|mutual\s+funds?)[^.\n%]{0,40}?(\d{1,3}(?:\.\d{1,2})?)\s*%",
            ],
        )
        pledged = self._extract_pct(
            text,
            [
                r"pledged\s+(?:or\s+encumbered\s+)?shares?[^.\n%]{0,40}?(\d{1,3}(?:\.\d{1,2})?)\s*%",
                r"shares?\s+pledged[^.\n%]{0,40}?(\d{1,3}(?:\.\d{1,2})?)\s*%",
            ],
        )

        if promoter is None and institutional is None and pledged is None:
            return self._unavailable()

        risk_flag = None
        if pledged is not None and pledged > 40.0:
            risk_flag = f"Pledged shares ({pledged:.1f}%) exceed 40% threshold"

        return {
            "available": True,
            "promoter_ownership_pct": promoter,
            "institutional_holdings_pct": institutional,
            "pledged_shares_pct": pledged,
            "risk_flag": risk_flag,
        }

    @staticmethod
    def _load_text(source: str) -> str:
        if not source:
            return ""
        if os.path.exists(source) and fitz:
            try:
                chunks = []
                with fitz.open(source) as doc:
                    for page in doc:
                        t = page.get_text()
                        if any(k in t.lower() for k in ("shareholding", "promoter", "pledged")):
                            chunks.append(t)
                return "\n".join(chunks)
            except Exception:
                return ""
        return source

    @staticmethod
    def _extract_pct(text: str, patterns) -> Optional[float]:
        for pat in patterns:
            m = re.search(pat, text, re.IGNORECASE)
            if m:
                try:
                    val = float(m.group(1))
                    if 0.0 <= val <= 100.0:
                        return round(val, 2)
                except ValueError:
                    continue
        return None

    @staticmethod
    def _unavailable() -> Dict[str, Any]:
        return {
            "available": False,
            "promoter_ownership_pct": None,
            "institutional_holdings_pct": None,
            "pledged_shares_pct": None,
            "risk_flag": None,
        }
