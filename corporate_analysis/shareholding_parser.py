class ShareholdingParser:
    def parse(self, text: str) -> dict:
        # Mock analysis
        return {
            "promoter_ownership_pct": 55.0,
            "institutional_holdings_pct": 25.0,
            "pledged_shares_pct": 45.0,
            "risk_flag": "Pledged shares exceed 40%"
        }
