"""Corporate network extractor from annual report disclosures (subsidiaries & related parties)."""
import os
import re
from typing import Dict, Any, Optional

try:
    import fitz
except ImportError:
    fitz = None


class CorporateNetworkAI:
    def analyze_network(self, company_name: str, document_path: Optional[str] = None) -> Dict[str, Any]:
        if not document_path or not os.path.exists(document_path) or not fitz:
            return {
                "available": False,
                "subsidiaries_mentioned": 0,
                "related_party_mentions": 0,
                "cross_guarantees_mentioned": 0,
            }

        subsidiaries = 0
        related_parties = 0
        cross_guarantees = 0
        try:
            with fitz.open(document_path) as doc:
                for page in doc:
                    lo = page.get_text().lower()
                    if "subsidiar" in lo:
                        subsidiaries += len(re.findall(r'\bsubsidiar(?:y|ies)\b', lo))
                    if "related party" in lo or "related parties" in lo:
                        related_parties += 1
                    if "corporate guarantee" in lo or "cross guarantee" in lo:
                        cross_guarantees += 1
        except Exception:
            pass

        return {
            "available": True,
            "subsidiaries_mentioned": subsidiaries,
            "related_party_mentions": related_parties,
            "cross_guarantees_mentioned": cross_guarantees,
        }
