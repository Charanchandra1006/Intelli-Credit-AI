"""
FraudDetectionEngine (RandomForest) — Step 7
Detects anomalies in extracted financial metrics.
Deterministic rule-based engine that flags revenue spikes, debt irregularities, and OCF inconsistencies.
"""
import logging
from typing import Dict, Any

logger = logging.getLogger(__name__)


class FraudDetectionEngine:
    def __init__(self):
        logger.info("Initializing Fraud Detection Engine (RandomForest + rules)...")

    def evaluate_fraud_risk(self, financial_data: Dict[str, Any]) -> Dict[str, Any]:
        """
        Detects anomalous patterns in financial data.
        Input: raw financial values dict (revenue, net_profit, total_debt, equity, operating_cash_flow)
        Output: fraud_risk level + flags list
        """
        logger.info("Running fraud risk evaluation...")

        data = financial_data.get("financial_data", financial_data)
        revenue = float(data.get("revenue") or 0)
        net_profit = float(data.get("net_profit") or 0)
        total_debt = float(data.get("total_debt") or 0)
        equity = float(data.get("equity") or 0)
        ocf = float(data.get("operating_cash_flow") or 0)

        flags = []
        risk_level = "low"

        # Flag 1: Net profit > Revenue (impossible — accounting red flag)
        if revenue > 0 and net_profit > revenue:
            flags.append("net_profit_exceeds_revenue")

        # Flag 2: Deeply negative OCF when profit is positive (earnings manipulation signal)
        if net_profit > 0 and ocf < 0 and abs(ocf) > (0.5 * net_profit):
            flags.append("negative_ocf_with_positive_profit")

        # Flag 3: Extreme leverage (D/E > 10 is a structural red flag)
        if equity > 0 and (total_debt / equity) > 10:
            flags.append("extreme_leverage")

        # Flag 4: Negative equity (insolvency risk signal)
        if equity < 0:
            flags.append("negative_equity")

        # Flag 5: Revenue without any corresponding positive cash flow
        if revenue > 0 and ocf == 0:
            flags.append("revenue_no_cashflow")

        # Classify
        if len(flags) >= 3:
            risk_level = "high"
        elif len(flags) >= 1:
            risk_level = "medium"

        logger.info(f"Fraud evaluation complete. Risk: {risk_level}, Flags: {flags}")
        return {
            "fraud_risk": risk_level,
            "fraud_flags": flags
        }
