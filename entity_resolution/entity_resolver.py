"""
entity_resolution/entity_resolver.py — Phase 2: Entity Resolution from Annual Reports.

Extracts and validates canonical corporate & people identifiers:
  - Company: legal_name, CIN (21-char), PAN (10-char), GSTIN (15-char), registered_office, industry, year
  - Directors / KMP: name, validated 8-digit DIN, designation
  - Promoters, Subsidiaries, and Statutory Auditors

Uses PyMuPDF targeted page scanning + strict regex validation + Gemini (temperature=0.0).
"""
import json
import logging
import os
import re
from typing import Any, Dict, List, Optional

try:
    import fitz
except ImportError:
    fitz = None

from google import genai
from google.genai import types

logger = logging.getLogger(__name__)

CIN_PATTERN = re.compile(r"\b([LU][0-9]{5}[A-Z]{2}[0-9]{4}[A-Z]{3}[0-9]{6})\b")
PAN_CONTEXT_PATTERN = re.compile(
    r"(?:pan|permanent\s+account\s+no\.?|permanent\s+account\s+number)[^A-Z0-9]{0,20}([A-Z]{5}[0-9]{4}[A-Z])\b",
    re.IGNORECASE,
)
PAN_STRICT = re.compile(r"^[A-Z]{5}[0-9]{4}[A-Z]$")
GSTIN_PATTERN = re.compile(r"\b([0-9]{2}[A-Z]{5}[0-9]{4}[A-Z][1-9A-Z]Z[0-9A-Z])\b")
DIN_CONTEXT_PATTERN = re.compile(r"(?:din|director\s+identification\s+no\.?)[^0-9]{0,15}([0-9]{8})\b", re.IGNORECASE)
DIN_STRICT = re.compile(r"^[0-9]{8}$")

GEMINI_MODELS = ["gemini-2.5-flash", "gemini-2.0-flash", "gemini-flash-latest"]

CORP_INFO_KWS = (
    "corporate identification", "corporate identity", "cin:", "cin ",
    "registered office", "corporate information", "statutory auditor",
    "secretarial auditor", "company secretary", "gstin", "permanent account",
)
BOARD_KWS = (
    "board of directors", "director identification", "din:", "din ",
    "managing director", "key managerial personnel", "corporate governance",
)
GROUP_KWS = (
    "subsidiary", "subsidiaries", "associate company", "joint venture",
    "form aoc-1", "aoc-1", "holding company", "promoter",
)


def validate_cin(val: Optional[str]) -> Optional[str]:
    if not val:
        return None
    s = re.sub(r"\s+", "", str(val).upper())
    return s if CIN_PATTERN.fullmatch(s) else None


def validate_pan(val: Optional[str]) -> Optional[str]:
    if not val:
        return None
    s = re.sub(r"\s+", "", str(val).upper())
    return s if PAN_STRICT.fullmatch(s) else None


def validate_gstin(val: Optional[str]) -> Optional[str]:
    if not val:
        return None
    s = re.sub(r"\s+", "", str(val).upper())
    return s if GSTIN_PATTERN.fullmatch(s) else None


def validate_din(val: Optional[str]) -> Optional[str]:
    if not val:
        return None
    s = re.sub(r"\s+", "", str(val))
    return s if DIN_STRICT.fullmatch(s) else None


class EntityResolver:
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
                logger.warning(f"[EntityResolver] Gemini init failed: {e}")

    def resolve(self, file_path: str, company_name: str) -> Dict[str, Any]:
        """Extract canonical identifiers, directors (with DIN), promoters, subsidiaries & auditors."""
        if not fitz or not file_path or not os.path.exists(file_path):
            return self._fallback_result(company_name)

        page_texts = self._read_pages(file_path)
        if not page_texts:
            return self._fallback_result(company_name)

        full_text = "\n".join(page_texts)
        regex_cins = list(dict.fromkeys(CIN_PATTERN.findall(full_text.upper())))
        regex_gstins = list(dict.fromkeys(GSTIN_PATTERN.findall(full_text.upper())))
        regex_pans = list(dict.fromkeys(m.upper() for m in PAN_CONTEXT_PATTERN.findall(full_text)))
        regex_dins = list(dict.fromkeys(DIN_CONTEXT_PATTERN.findall(full_text)))

        if not regex_pans and regex_gstins:
            derived_pan = validate_pan(regex_gstins[0][2:12])
            if derived_pan:
                regex_pans.append(derived_pan)

        excerpts = self._select_excerpts(page_texts)
        llm_data = self._extract_with_gemini(
            company_name=company_name,
            excerpts=excerpts,
            candidate_cins=regex_cins[:5],
            candidate_dins=regex_dins[:15],
        )

        cin = validate_cin(llm_data.get("cin")) or (regex_cins[0] if regex_cins else None)
        gstin = validate_gstin(llm_data.get("gstin")) or (regex_gstins[0] if regex_gstins else None)
        pan = validate_pan(llm_data.get("pan")) or (regex_pans[0] if regex_pans else None)
        if not pan and gstin:
            pan = validate_pan(gstin[2:12])

        directors = self._normalize_directors(llm_data.get("directors") or [])
        promoters = self._normalize_promoters(llm_data.get("promoters") or [])
        subsidiaries = self._normalize_subsidiaries(llm_data.get("subsidiaries") or [])
        auditors = self._normalize_auditors(llm_data.get("auditors") or [])

        legal_name = (llm_data.get("legal_name") or "").strip() or company_name.strip()
        reg_office = (llm_data.get("registered_office") or "").strip() or None
        industry = (llm_data.get("industry") or "").strip() or None
        year_inc = llm_data.get("year_of_incorporation")
        if not year_inc and cin:
            try:
                year_inc = int(cin[7:11])  # Indian CIN positions 8-11 encode incorporation year
            except Exception:
                year_inc = None

        if cin:
            confidence = 0.95
        elif pan or gstin or any(d.get("din") for d in directors):
            confidence = 0.75
        else:
            confidence = 0.45

        city = reg_office.split(",")[0].strip() if reg_office else ""
        anchor_parts = [f'"{legal_name}"']
        if cin:
            anchor_parts.append(f'"{cin}"')
        elif city and city.lower() != "unknown":
            anchor_parts.append(f'"{city}"')

        result = {
            "legal_name": legal_name,
            "cin": cin,
            "pan": pan,
            "gstin": gstin,
            "registered_office": reg_office,
            "industry": industry,
            "year_of_incorporation": year_inc,
            "directors": directors,
            "promoters": promoters,
            "subsidiaries": subsidiaries,
            "auditors": auditors,
            "regex_candidates": {
                "cins": regex_cins[:5],
                "pans": regex_pans[:5],
                "gstins": regex_gstins[:5],
                "dins": regex_dins[:15],
            },
            "resolution_confidence": confidence,
            "search_anchor": " ".join(anchor_parts),
        }
        logger.info(
            f"[EntityResolver] company='{legal_name}' cin={cin} pan={pan} gstin={gstin} "
            f"directors={len(directors)} subs={len(subsidiaries)} conf={confidence}"
        )
        return result

    @staticmethod
    def _read_pages(file_path: str) -> List[str]:
        pages = []
        try:
            with fitz.open(file_path) as doc:
                for page in doc:
                    pages.append(page.get_text())
        except Exception as e:
            logger.warning(f"[EntityResolver] PDF read error: {e}")
        return pages

    @staticmethod
    def _select_excerpts(page_texts: List[str]) -> str:
        corp_pages, board_pages, group_pages = [], [], []
        for idx, txt in enumerate(page_texts):
            lo = txt.lower()
            if idx < 4 or any(k in lo for k in CORP_INFO_KWS):
                corp_pages.append(f"--- Page {idx + 1} ---\n{txt[:3000]}")
            if any(k in lo for k in BOARD_KWS):
                board_pages.append(f"--- Page {idx + 1} ---\n{txt[:3000]}")
            if any(k in lo for k in GROUP_KWS):
                group_pages.append(f"--- Page {idx + 1} ---\n{txt[:2500]}")

        selected = corp_pages[:3] + board_pages[:3] + group_pages[:2]
        # Deduplicate while preserving order
        seen = set()
        unique = []
        for s in selected:
            key = s[:60]
            if key not in seen:
                seen.add(key)
                unique.append(s)
        return "\n".join(unique)[:15000]

    def _extract_with_gemini(
        self,
        company_name: str,
        excerpts: str,
        candidate_cins: List[str],
        candidate_dins: List[str],
    ) -> Dict[str, Any]:
        if not self.client or not excerpts.strip():
            return {}

        prompt = f"""Extract canonical corporate entity resolution details from this Indian annual report for "{company_name}".
Return ONLY a valid JSON object matching this exact schema (use null or [] when absent, never guess):
{{
  "legal_name": "<full registered corporate name>",
  "cin": "<21-character CIN or null>",
  "pan": "<10-character PAN or null>",
  "gstin": "<15-character GSTIN or null>",
  "registered_office": "<city, state or null>",
  "industry": "<industry/sector or null>",
  "year_of_incorporation": <4-digit year integer or null>,
  "directors": [{{"name": "<full name>", "din": "<8-digit DIN or null>", "designation": "<role>"}}],
  "promoters": [{{"name": "<name>", "type": "individual|corporate", "din_or_cin": "<id or null>"}}],
  "subsidiaries": [{{"name": "<subsidiary/associate name>", "cin": "<21-char CIN or null>", "relationship": "subsidiary|associate|joint_venture"}}],
  "auditors": [{{"name": "<audit firm name>", "firm_reg_no": "<FRN or null>"}}]
}}

Regex-detected CIN candidates in document: {candidate_cins}
Regex-detected DIN candidates in document: {candidate_dins}

Document excerpts:
{excerpts}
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
                m = re.search(r"\{[\s\S]*\}", clean)
                if m:
                    return json.loads(m.group(0))
            except Exception as e:
                err = str(e)
                if any(c in err for c in ("401", "403", "404")):
                    break
                logger.warning(f"[EntityResolver] {model_name} failed: {err[:160]}")
        return {}

    @staticmethod
    def _normalize_directors(items: List[Any]) -> List[Dict[str, Any]]:
        out = []
        seen = set()
        for item in items:
            if not isinstance(item, dict):
                continue
            name = (item.get("name") or "").strip()
            if not name:
                continue
            din = validate_din(item.get("din"))
            key = din or name.lower()
            if key in seen:
                continue
            seen.add(key)
            out.append({
                "name": name,
                "din": din,
                "designation": (item.get("designation") or "Director").strip(),
            })
        return out[:20]

    @staticmethod
    def _normalize_promoters(items: List[Any]) -> List[Dict[str, Any]]:
        out = []
        seen = set()
        for item in items:
            if not isinstance(item, dict):
                continue
            name = (item.get("name") or "").strip()
            if not name or name.lower() in seen:
                continue
            seen.add(name.lower())
            raw_id = item.get("din_or_cin")
            valid_id = validate_cin(raw_id) or validate_din(raw_id)
            out.append({
                "name": name,
                "type": (item.get("type") or "corporate").strip().lower(),
                "din_or_cin": valid_id,
            })
        return out[:15]

    @staticmethod
    def _normalize_subsidiaries(items: List[Any]) -> List[Dict[str, Any]]:
        out = []
        seen = set()
        for item in items:
            if not isinstance(item, dict):
                continue
            name = (item.get("name") or "").strip()
            if not name or name.lower() in seen:
                continue
            seen.add(name.lower())
            out.append({
                "name": name,
                "cin": validate_cin(item.get("cin")),
                "relationship": (item.get("relationship") or "subsidiary").strip().lower(),
            })
        return out[:25]

    @staticmethod
    def _normalize_auditors(items: List[Any]) -> List[Dict[str, Any]]:
        out = []
        seen = set()
        for item in items:
            if not isinstance(item, dict):
                continue
            name = (item.get("name") or "").strip()
            if not name or name.lower() in seen:
                continue
            seen.add(name.lower())
            out.append({
                "name": name,
                "firm_reg_no": (item.get("firm_reg_no") or "").strip() or None,
            })
        return out[:5]

    @staticmethod
    def _fallback_result(company_name: str) -> Dict[str, Any]:
        return {
            "legal_name": company_name.strip(),
            "cin": None,
            "pan": None,
            "gstin": None,
            "registered_office": None,
            "industry": None,
            "year_of_incorporation": None,
            "directors": [],
            "promoters": [],
            "subsidiaries": [],
            "auditors": [],
            "regex_candidates": {"cins": [], "pans": [], "gstins": [], "dins": []},
            "resolution_confidence": 0.45,
            "search_anchor": f'"{company_name.strip()}"',
        }
