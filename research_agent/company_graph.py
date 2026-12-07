import logging
from typing import Dict, Any

logger = logging.getLogger(__name__)

class CorporateIntelligenceGraph:
    def __init__(self):
        logger.info("Initializing Corporate Intelligence Graph...")

    def map_company_network(
        self,
        company_name: str,
        external_intelligence: Dict[str, Any] = None,
        corporate_network: Dict[str, Any] = None,
    ) -> Dict[str, Any]:
        """
        Derive corporate network risk signals from actual external intelligence
        and PDF corporate network extraction (zero hardcoded penalties).
        """
        logger.info(f"Mapping corporate graph for {company_name}")
        intel = external_intelligence or {}
        net = corporate_network or {}

        litigation_cases = int(intel.get("litigation_cases") or 0)
        sector_risk = str(intel.get("sector_risk") or "low").lower()
        peer_risk = 0.75 if sector_risk == "high" else 0.45 if sector_risk == "moderate" else 0.20

        return {
            "corporate_graph": {
                "subsidiary_count": int(net.get("subsidiaries_mentioned") or 0),
                "related_party_transactions": int(net.get("related_party_mentions") or 0),
                "director_risk_flags": 1 if litigation_cases > 2 else 0,
                "industry_peer_risk": peer_risk,
            }
        }
