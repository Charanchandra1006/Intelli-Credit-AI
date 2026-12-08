"""
caf_engine/caf_extractor.py
Extracts structured CAF (Credit Application Form) fields from a PDF:
  - company_profile: name, industry, HQ, year of incorporation
  - financials: revenue, net_profit, ebitda, total_debt, net_worth, ocf
  - ratios: debt_to_equity, roe, ebitda_margin
  - segments: list of business segments detected
  - management: board/CEO names
  - risk_flags: detected anomalies

Uses PyMuPDF text + Gemini for NER and segment detection.
"""
import os
import re
import json
import logging
import time
from typing import Dict, Any, List

try:
    import fitz
except ImportError:
    fitz = None

from google import genai
from google.genai import types

logger = logging.getLogger(__name__)

GEMINI_MODELS = ["gemini-2.5-flash", "gemini-2.0-flash", "gemini-flash-latest"]

SEGMENT_KEYWORDS = [
    "oil to chemicals", "retail", "digital", "telecom", "refining",
    "petrochemicals", "media", "financial services", "real estate",
    "energy", "textile", "agriculture", "infrastructure", "pharma",
    "technology", "banking", "insurance", "logistics", "healthcare"
]

MGMT_SECTION_KEYWORDS = [
    "board of directors", "leadership team", "management team",
    "key managerial", "directors", "chief executive", "managing director"
]


class CAFExtractor:
    def __init__(self):
        self.api_key = os.getenv("GEMINI_API_KEY")
        self.client = None
        if self.api_key:
            try:
                self.client = genai.Client(
                    api_key=self.api_key,
                    http_options=types.HttpOptions(timeout=45_000),
                )
            except Exception as e:
                logger.error(f"Gemini client init failed: {e}")

    # ------------------------------------------------------------------
    def extract(self, file_path: str, financial_data: Dict[str, Any] = None, skip_financials: bool = False) -> Dict[str, Any]:
        """Main entry point — returns full CAF JSON.
        When skip_financials=True (or financial_data is supplied), avoids burning an extra
        Gemini call on cover pages (text[:20000]).
        """
        if not fitz or not os.path.exists(file_path):
            return self._empty_caf("File not found or PyMuPDF unavailable")

        logger.info(f"[CAF] Extracting from: {file_path}")
        all_text, page_texts = self._read_pdf(file_path)

        if financial_data is not None:
            fin = dict(financial_data)
            if "net_worth" not in fin:
                fin["net_worth"] = fin.get("equity", 0)
            financials = fin
        elif skip_financials:
            financials = self._zero_financials()
        else:
            financials = self._extract_financials_from_text(all_text)

        segments   = self._detect_segments(all_text)
        management = self._detect_management(all_text, page_texts)
        profile    = self._extract_profile(all_text, page_texts)
        ratios     = self._compute_ratios(financials)
        risk_flags = [] if skip_financials else self._detect_risk_flags(financials, ratios)

        caf = {
            "company_profile": profile,
            "financials": financials,
            "ratios": ratios,
            "segments": segments,
            "management": management,
            "risk_flags": risk_flags,
        }
        logger.info(f"[CAF] Extraction complete. Risk flags: {risk_flags}")
        return caf

    # ------------------------------------------------------------------
    def _read_pdf(self, file_path: str):
        """Read all pages, return (full_text, list_of_page_texts)."""
        page_texts = []
        with fitz.open(file_path) as doc:
            for page in doc:
                page_texts.append(page.get_text())
        return "\n".join(page_texts), page_texts

    # ------------------------------------------------------------------
    def _extract_financials_from_text(self, text: str) -> Dict[str, Any]:
        """Use Gemini to extract financials. Falls back to zeros on failure."""
        if not self.client:
            return self._zero_financials()

        prompt = f"""Extract financial data from this Indian corporate annual report.
Return ONLY raw JSON, no markdown, no explanation.

UNIT HANDLING:
- If unit is "Lakhs" → multiply by 100000
- If unit is "Crores" → multiply by 10000000
- Use as-is if already 9+ digits

Extract (use 0 if not found):
{{
  "revenue": <number>,
  "net_profit": <number>,
  "ebitda": <number>,
  "total_debt": <number>,
  "net_worth": <number>,
  "operating_cash_flow": <number>
}}

Document:
{text[:20000]}
"""
        for model_name in GEMINI_MODELS:
            try:
                response = self.client.models.generate_content(
                    model=model_name,
                    contents=prompt,
                    config=types.GenerateContentConfig(
                        temperature=0.0,
                        response_mime_type="application/json",
                    ),
                )
                raw = response.text.strip()
                clean = re.sub(r"^```(?:json)?\s*|\s*```$", "", raw, flags=re.IGNORECASE).strip()
                match = re.search(r'\{[\s\S]*\}', clean)
                if match:
                    return json.loads(match.group(0))
            except Exception as e:
                if "429" in str(e) or "RESOURCE_EXHAUSTED" in str(e):
                    time.sleep(3)
                    continue
                logger.error(f"[CAF] Financial extraction failed: {e}")
                break
        return self._zero_financials()

    # ------------------------------------------------------------------
    def _detect_segments(self, text: str) -> List[str]:
        """Scan text for known business segment keywords."""
        found = []
        lower = text.lower()
        for seg in SEGMENT_KEYWORDS:
            if seg in lower:
                found.append(seg.title())
        # Deduplicate, limit to 8
        return list(dict.fromkeys(found))[:8]

    # ------------------------------------------------------------------
    def _detect_management(self, full_text: str, page_texts: List[str]) -> List[Dict[str, str]]:
        """Find names near board/management section headings (max 2 Gemini calls)."""
        management = []
        calls = 0
        for page_text in page_texts:
            lower = page_text.lower()
            if any(kw in lower for kw in MGMT_SECTION_KEYWORDS):
                names = self._extract_names_from_page(page_text)
                calls += 1
                management.extend(names)
                if len(management) >= 10 or calls >= 2:
                    break

        return management[:10]

    def _extract_names_from_page(self, text: str) -> List[Dict[str, str]]:
        if not self.client:
            return []
        prompt = f"""From this text extract board member / director names and designations.
Return JSON array: [{{"name": "...", "designation": "..."}}]
Return empty array [] if none found. No markdown.

Text:
{text[:3000]}
"""
        for model_name in GEMINI_MODELS:
            try:
                response = self.client.models.generate_content(
                    model=model_name,
                    contents=prompt,
                    config=types.GenerateContentConfig(
                        temperature=0.0,
                        response_mime_type="application/json",
                    ),
                )
                raw = response.text.strip()
                clean = re.sub(r"^```(?:json)?\s*|\s*```$", "", raw, flags=re.IGNORECASE).strip()
                match = re.search(r'\[[\s\S]*\]', clean)
                if match:
                    return json.loads(match.group(0))
            except Exception as e:
                if "429" in str(e) or "RESOURCE_EXHAUSTED" in str(e):
                    time.sleep(3)
                    continue
                break
        return []

    # ------------------------------------------------------------------
    def _extract_profile(self, text: str, page_texts_or_fin: Any) -> Dict[str, Any]:
        """Extract company name, industry, HQ, year of incorporation from corporate info pages."""
        profile = {
            "company_name": "Unknown",
            "industry": "Unknown",
            "headquarters": "Unknown",
            "year_of_incorporation": None,
        }
        if not self.client:
            return profile

        corp_snippets = [text[:4000]]
        if isinstance(page_texts_or_fin, list):
            for pt in page_texts_or_fin:
                lo = pt.lower()
                if any(k in lo for k in ("corporate information", "registered office", "cin:", "incorporated in", "about us")):
                    corp_snippets.append(pt[:3000])
                    if len(corp_snippets) >= 4:
                        break
        snippet_text = "\n---\n".join(corp_snippets)[:12000]

        prompt = f"""From this corporate annual report extract:
Return ONLY raw JSON, no markdown.
{{
  "company_name": "...",
  "industry": "...",
  "headquarters": "city, country",
  "year_of_incorporation": <year as number or null>
}}

Document excerpts:
{snippet_text}
"""
        for model_name in GEMINI_MODELS:
            try:
                response = self.client.models.generate_content(
                    model=model_name,
                    contents=prompt,
                    config=types.GenerateContentConfig(
                        temperature=0.0,
                        response_mime_type="application/json",
                    ),
                )
                raw = response.text.strip()
                clean = re.sub(r"^```(?:json)?\s*|\s*```$", "", raw, flags=re.IGNORECASE).strip()
                match = re.search(r'\{[\s\S]*\}', clean)
                if match:
                    result = json.loads(match.group(0))
                    profile.update({k: v for k, v in result.items() if v})
                    return profile
            except Exception as e:
                if "429" in str(e) or "RESOURCE_EXHAUSTED" in str(e):
                    time.sleep(3)
                    continue
                break
        return profile

    # ------------------------------------------------------------------
    def _compute_ratios(self, fin: Dict) -> Dict[str, float]:
        revenue  = float(fin.get("revenue") or 1)
        profit   = float(fin.get("net_profit") or 0)
        ebitda   = float(fin.get("ebitda") or 0)
        debt     = float(fin.get("total_debt") or 0)
        worth    = float(fin.get("net_worth") or 1)

        return {
            "debt_to_equity":  round(debt / worth, 4)  if worth else 0,
            "roe":             round(profit / worth, 4) if worth else 0,
            "ebitda_margin":   round(ebitda / revenue, 4) if revenue else 0,
        }

    # ------------------------------------------------------------------
    def _detect_risk_flags(self, fin: Dict, ratios: Dict) -> List[str]:
        flags = []
        revenue = float(fin.get("revenue") or 0)
        profit  = float(fin.get("net_profit") or 0)
        debt    = float(fin.get("total_debt") or 0)
        worth   = float(fin.get("net_worth") or 1)
        de      = ratios.get("debt_to_equity", 0)

        if revenue > 0 and profit < 0:
            flags.append("Revenue positive but net profit negative — margin compression risk")
        if de > 3.0:
            flags.append(f"High leverage: Debt/Equity = {de:.2f}x (>3.0 threshold)")
        if debt > revenue * 2:
            flags.append("Total debt exceeds 2× annual revenue")
        for field in ["revenue", "net_profit", "total_debt", "net_worth"]:
            if not fin.get(field):
                flags.append(f"Missing financial field: {field}")

        return flags

    # ------------------------------------------------------------------
    def _zero_financials(self) -> Dict:
        return {k: 0 for k in ["revenue", "net_profit", "ebitda", "total_debt", "net_worth", "operating_cash_flow"]}

    def _empty_caf(self, reason: str) -> Dict:
        return {
            "company_profile": {"company_name": "Unknown", "industry": "Unknown", "headquarters": "Unknown", "year_of_incorporation": None},
            "financials": self._zero_financials(),
            "ratios": {},
            "segments": [],
            "management": [],
            "risk_flags": [reason],
        }
