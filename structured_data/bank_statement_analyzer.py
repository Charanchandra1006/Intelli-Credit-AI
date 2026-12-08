"""Bank Statement & Repayment Behaviour Analyzer."""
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
                "emi_bounces": None,
                "emi_payments": None,
                "emi_outflow_total": None,
                "related_party_transfers": None,
                "total_credits": None,
                "total_debits": None,
                "net_cash_flow_ratio": None,
                "repayment_discipline": None,
            }

        bounces = int(statement_data.get("cheque_bounces") or 0)
        emi_bounces = int(statement_data.get("emi_bounces") or 0)
        emi_payments = int(statement_data.get("emi_payments") or 0)
        emi_outflow_total = float(statement_data.get("emi_outflow_total") or 0)
        withdrawals = int(statement_data.get("unusual_withdrawals") or 0)
        rel_party = int(statement_data.get("related_party_transfers") or 0)
        total_credits = float(statement_data.get("total_credits") or 0)
        total_debits = float(statement_data.get("total_debits") or 0)

        net_ratio = round(total_credits / total_debits, 2) if total_debits > 0 and total_credits > 0 else None
        score = min(100, bounces * 20 + emi_bounces * 15 + withdrawals * 10 + rel_party * 5)

        if emi_bounces > 0 or bounces >= 2 or score > 60:
            discipline = "STRESSED"
        elif bounces == 1 or withdrawals > 0 or score >= 25:
            discipline = "IRREGULAR"
        else:
            discipline = "REGULAR"

        return {
            "available": True,
            "status": "analyzed",
            "cash_flow_risk_score": score,
            "unusual_withdrawals": withdrawals,
            "cheque_bounces": bounces,
            "emi_bounces": emi_bounces,
            "emi_payments": emi_payments,
            "emi_outflow_total": round(emi_outflow_total, 2),
            "related_party_transfers": rel_party,
            "total_credits": round(total_credits, 2) if total_credits > 0 else None,
            "total_debits": round(total_debits, 2) if total_debits > 0 else None,
            "net_cash_flow_ratio": net_ratio,
            "repayment_discipline": discipline,
        }
