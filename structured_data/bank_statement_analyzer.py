"""Bank Statement Analyzer — scores cash-flow distress, cheque bounces, and total credits/debits."""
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
                "total_credits": None,
                "total_debits": None,
            }
        bounces = int(statement_data.get("cheque_bounces") or 0)
        withdrawals = int(statement_data.get("unusual_withdrawals") or 0)
        rel_party = int(statement_data.get("related_party_transfers") or 0)
        total_credits = float(statement_data.get("total_credits") or 0)
        total_debits = float(statement_data.get("total_debits") or 0)
        score = min(100, bounces * 20 + withdrawals * 10 + rel_party * 5)
        return {
            "available": True,
            "status": "analyzed",
            "cash_flow_risk_score": score,
            "unusual_withdrawals": withdrawals,
            "cheque_bounces": bounces,
            "related_party_transfers": rel_party,
            "total_credits": round(total_credits, 2) if total_credits > 0 else None,
            "total_debits": round(total_debits, 2) if total_debits > 0 else None,
        }
