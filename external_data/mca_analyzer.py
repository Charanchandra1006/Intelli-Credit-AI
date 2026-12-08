"""MCA & Statutory Registry Analyzer — decodes CIN structure, scans annual report CARO/Auditor/Charge disclosures, and cross-checks public registry listings."""
import os
import re
from typing import Any, Dict, List, Optional

try:
    import fitz
except ImportError:
    fitz = None

from utils.logger import get_logger

logger = get_logger(__name__)

ROC_STATES = {
    "AP": "Andhra Pradesh",
    "AR": "Arunachal Pradesh",
    "AS": "Assam",
    "BR": "Bihar",
    "CG": "Chhattisgarh",
    "CH": "Chandigarh",
    "DD": "Daman and Diu",
    "DL": "Delhi",
    "DN": "Dadra and Nagar Haveli",
    "GA": "Goa",
    "GJ": "Gujarat",
    "HP": "Himachal Pradesh",
    "HR": "Haryana",
    "JH": "Jharkhand",
    "JK": "Jammu and Kashmir",
    "KA": "Karnataka",
    "KL": "Kerala",
    "LD": "Lakshadweep",
    "MH": "Maharashtra",
    "ML": "Meghalaya",
    "MN": "Manipur",
    "MP": "Madhya Pradesh",
    "MZ": "Mizoram",
    "NL": "Nagaland",
    "OR": "Odisha",
    "OD": "Odisha",
    "PB": "Punjab",
    "PY": "Puducherry",
    "RJ": "Rajasthan",
    "SK": "Sikkim",
    "TG": "Telangana",
    "TN": "Tamil Nadu",
    "TR": "Tripura",
    "UK": "Uttarakhand",
    "UP": "Uttar Pradesh",
    "UR": "Uttarakhand",
    "WB": "West Bengal",
}

COMPANY_CATEGORIES = {
    "PTC": "Private Limited Company",
    "PLC": "Public Limited Company",
    "FTC": "Foreign Company Subsidiary",
    "FLC": "Foreign Company",
    "OPC": "One Person Company",
    "GAP": "Section 8 / Not-for-Profit",
    "NPL": "Nidhi / Section 8",
    "GOI": "Government of India Company",
    "SGC": "State Government Company",
    "ULL": "Unlimited Liability Company",
}

CIN_RE = re.compile(r"^([LU])(\d{5})([A-Z]{2})(\d{4})([A-Z]{3})(\d{6})$")


def decode_cin(cin: Optional[str]) -> Optional[Dict[str, Any]]:
    """Deterministically decode a 21-character Indian Corporate Identification Number."""
    if not cin:
        return None
    cleaned = re.sub(r"[^A-Z0-9]", "", str(cin).upper())
    m = CIN_RE.match(cleaned)
    if not m:
        return None
    listing_code, nic_code, state_code, year_str, category_code, reg_no = m.groups()
    return {
        "cin": cleaned,
        "listing_status": "Listed" if listing_code == "L" else "Unlisted",
        "nic_code": nic_code,
        "roc_state_code": state_code,
        "roc_state": ROC_STATES.get(state_code, state_code),
        "incorporation_year": int(year_str),
        "company_category_code": category_code,
        "company_category": COMPANY_CATEGORIES.get(category_code, category_code),
        "roc_registration_no": reg_no,
    }


def _has_affirmative_issue(text_lower: str, issue_patterns: List[str], negation_patterns: List[str]) -> bool:
    for pat in issue_patterns:
        for m in re.finditer(pat, text_lower):
            window = text_lower[max(0, m.start() - 60): min(len(text_lower), m.end() + 80)]
            if any(re.search(neg, window) for neg in negation_patterns):
                continue
            return True
    return False


class MCAAnalyzer:
    """Extracts statutory governance, CARO, charge & auditor disclosures and cross-checks public registry."""

    def analyze(
        self,
        company_name: str,
        cin: Optional[str] = None,
        pan: Optional[str] = None,
        gstin: Optional[str] = None,
        document_path: Optional[str] = None,
        entity_resolution: Optional[Dict[str, Any]] = None,
        tavily_client: Any = None,
    ) -> Dict[str, Any]:
        er = entity_resolution or {}
        resolved_cin = cin or er.get("cin")
        cin_decoded = decode_cin(resolved_cin)

        pdf_disclosures = self._scan_pdf_disclosures(document_path)
        public_sources = self._lookup_public_registry(company_name, resolved_cin, tavily_client)

        auditors = er.get("auditors") or []
        directors = er.get("directors") or []
        has_any_signal = bool(cin_decoded or pdf_disclosures.get("scanned") or public_sources)

        if not has_any_signal:
            return {
                "available": False,
                "status": "not_provided",
                "cin_decoded": None,
                "auditor_opinion": None,
                "going_concern_uncertainty": False,
                "caro_default_reported": False,
                "registered_charges_disclosed": False,
                "contingent_liabilities_mentioned": 0,
                "director_count": len(directors),
                "auditors": auditors,
                "governance_flags": [],
                "public_registry_sources": [],
                "pdf_disclosures": {},
            }

        flags: List[str] = []
        opinion = pdf_disclosures.get("auditor_opinion")
        if opinion in ("Qualified Opinion", "Adverse / Disclaimer"):
            flags.append(f"Statutory Auditor issued {opinion}")
        if pdf_disclosures.get("going_concern_uncertainty"):
            flags.append("Material uncertainty related to going concern noted in report")
        if pdf_disclosures.get("caro_default_reported"):
            flags.append("CARO / Auditor disclosure indicates loan/borrowing repayment delay or default")
        for s in public_sources:
            sn_lo = (s.get("snippet") or "").lower()
            if any(k in sn_lo for k in ("strike off", "struck off", "defaulter", "under liquidation", "cirp")):
                flags.append(f"Public registry alert ({s.get('registry', 'MCA')}): {(s.get('title') or s.get('url'))}")

        return {
            "available": True,
            "status": "ok",
            "cin": resolved_cin,
            "pan": pan or er.get("pan"),
            "gstin": gstin or er.get("gstin"),
            "cin_decoded": cin_decoded,
            "auditor_opinion": opinion,
            "going_concern_uncertainty": bool(pdf_disclosures.get("going_concern_uncertainty")),
            "caro_default_reported": bool(pdf_disclosures.get("caro_default_reported")),
            "registered_charges_disclosed": bool(pdf_disclosures.get("charges_disclosed")),
            "contingent_liabilities_mentioned": int(pdf_disclosures.get("contingent_mentions", 0)),
            "director_count": len(directors),
            "auditors": auditors,
            "governance_flags": flags,
            "public_registry_sources": public_sources,
            "pdf_disclosures": pdf_disclosures,
        }

    def _scan_pdf_disclosures(self, document_path: Optional[str]) -> Dict[str, Any]:
        if not document_path or not os.path.exists(document_path) or not fitz:
            return {"scanned": False}

        relevant_texts: List[str] = []
        charges_mentions = 0
        contingent_mentions = 0
        caro_pages = 0
        related_party_pages = 0

        try:
            with fitz.open(document_path) as doc:
                for page in doc:
                    txt = page.get_text()
                    lo = txt.lower()
                    if any(k in lo for k in ("independent auditor", "caro", "going concern", "basis for opinion")):
                        relevant_texts.append(txt[:5000])
                    if "caro" in lo or "companies (auditor's report)" in lo:
                        caro_pages += 1
                    if any(k in lo for k in ("hypothecation", "registered charge", "creation of charge", "satisfaction of charge", "security created")):
                        charges_mentions += 1
                    if "contingent liabilit" in lo:
                        contingent_mentions += 1
                    if "related party" in lo:
                        related_party_pages += 1
        except Exception as exc:
            logger.warning(f"MCA PDF disclosure scan failed: {exc}")
            return {"scanned": False}

        combined = "\n".join(relevant_texts).lower()

        # Auditor opinion detection
        if re.search(r"\b(adverse opinion|disclaimer of opinion)\b", combined):
            auditor_opinion = "Adverse / Disclaimer"
        elif re.search(r"\bqualified opinion\b|\bexcept for the effects\b", combined):
            auditor_opinion = "Qualified Opinion"
        elif re.search(r"\bemphasis of matter\b", combined):
            auditor_opinion = "Emphasis of Matter"
        elif re.search(r"\bunmodified opinion\b|\btrue and fair view\b", combined):
            auditor_opinion = "Unmodified / Clean"
        else:
            auditor_opinion = "Not explicitly stated"

        going_concern = _has_affirmative_issue(
            combined,
            [r"material uncertainty\s+(?:exists\s+)?(?:related\s+to\s+)?going concern"],
            [r"\bno\s+material\s+uncertainty\b", r"\bnot\s+found\s+any\s+material\s+uncertainty\b", r"\bdoes\s+not\s+exist\b"],
        )

        caro_default = _has_affirmative_issue(
            combined,
            [r"default(?:ed)?\s+in\s+repayment\s+of\s+(?:loans|borrowings|dues)"],
            [r"\bhas\s+not\s+defaulted\b", r"\bno\s+default\b", r"\bnot\s+committed\s+any\s+default\b"],
        )

        return {
            "scanned": True,
            "auditor_opinion": auditor_opinion,
            "going_concern_uncertainty": going_concern,
            "caro_default_reported": caro_default,
            "charges_disclosed": charges_mentions > 0,
            "charges_page_mentions": charges_mentions,
            "contingent_mentions": contingent_mentions,
            "caro_pages": caro_pages,
            "related_party_pages": related_party_pages,
        }

    def _lookup_public_registry(
        self,
        company_name: str,
        cin: Optional[str],
        tavily_client: Any,
    ) -> List[Dict[str, Any]]:
        if not tavily_client:
            return []
        query = (
            f'"{cin}" MCA OR ZaubaCorp OR Tofler OR "credit rating"'
            if cin
            else f'"{company_name}" MCA "CIN" OR "ZaubaCorp" OR "Tofler"'
        )
        results: List[Dict[str, Any]] = []
        try:
            resp = tavily_client.search(query=query, search_depth="basic", max_results=3)
            for item in resp.get("results", []):
                url = (item.get("url") or "").strip()
                title = (item.get("title") or "").strip()
                snippet = (item.get("content") or "").strip()
                if not snippet:
                    continue
                hay = f"{title} {snippet}".lower()
                if cin and cin.lower() not in hay and company_name.lower().split()[0] not in hay:
                    continue
                registry = "MCA / Corporate Registry"
                if "zaubacorp" in url.lower():
                    registry = "ZaubaCorp"
                elif "tofler" in url.lower():
                    registry = "Tofler"
                elif "mca.gov.in" in url.lower():
                    registry = "MCA21"
                results.append({
                    "registry": registry,
                    "title": title,
                    "url": url,
                    "published_date": item.get("published_date") or "",
                    "snippet": snippet[:400],
                })
        except Exception as exc:
            logger.warning(f"Public MCA registry lookup failed: {exc}")
        return results[:3]
