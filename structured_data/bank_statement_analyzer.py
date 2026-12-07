"""Bank Statement Analyzer — requires statement data; returns unavailable state when not provided."""
from typing import Any, Dict


class BankStatementAnalyzer:
    def analyze(self, statement_data: Any) -> Dict[str, Any]:
        if not statement_data:
            return {
                "available": False,
                "status": "not_provided",
                "cash_flow_risk_score": None,
                "unusual_withdrawals": None,
                "cheque_bounces": None,
                "related_party_transfers": None,
            }
        bounces = int(statement_data.get("cheque_bounces") or 0)
        withdrawals = int(statement_data.get("unusual_withdrawals") or 0)
        score = min(100, bounces * 20 + withdrawals * 10)
        return {
            "available": True,
            "status": "analyzed",
            "cash_flow_risk_score": score,
            "unusual_withdrawals": withdrawals,
            "cheque_bounces": bounces,
            "related_party_transfers": int(statement_data.get("related_party_transfers") or 0),
        }
