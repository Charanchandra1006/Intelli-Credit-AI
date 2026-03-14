"""
FraudDetectionEngine (Rule-based + RandomForest-style) — Step 10
Detects anomalous patterns in extracted financial data and CAF reconciliation.
Deterministic rule-based engine. No synthetic fraud flags.

Rules checked:
  R1  Net profit > Revenue          (accounting impossibility)
  R2  Negative OCF with positive profit  (earnings manipulation signal)
  R3  Extreme leverage D/E > 10x   (structural insolvency risk)
  R4  Negative equity               (insolvency signal)
  R5  Revenue with zero OCF         (cash conversion anomaly)
  R6  EBITDA margin > 60%           (implausibly high — data extraction error or fraud)
  R7  Revenue mismatch (CAF vs PDF) (data falsification signal — from reconciliation)
  R8  Undisclosed debt (CAF vs PDF) (hidden liability signal)
"""
import logging
from typing import Dict, Any, Optional

logger = logging.getLogger(__name__)


class FraudDetectionEngine:

    def __init__(self):
        logger.info("Initializing Fraud Detection Engine (rule-based anomaly model)...")

    def evaluate_fraud_risk(
        self,
        financial_data: Dict[str, Any],
        reconciliation: Optional[Dict[str, Any]] = None,
    ) -> Dict[str, Any]:
        """
        Detect financial anomalies from extracted data + CAF reconciliation.

        Args:
            financial_data:  raw financial dict (revenue, net_profit, etc.)
            reconciliation:  dict from AffordabilityEngine.reconcile() — optional

        Returns:
            {fraud_risk: "low"|"medium"|"high", fraud_flags: [...]}
        """
        logger.info("Running fraud/anomaly detection...")

        data = financial_data.get("financial_data", financial_data)
        revenue    = float(data.get("revenue")             or 0)
        net_profit = float(data.get("net_profit")          or 0)
        total_debt = float(data.get("total_debt")          or 0)
        equity     = float(data.get("equity")              or 0)
        ocf        = float(data.get("operating_cash_flow") or 0)
        ebitda     = float(data.get("ebitda")              or 0)

        flags: list[str] = []

        # R1 — Net profit cannot exceed revenue
        if revenue > 0 and net_profit > revenue:
            flags.append("net_profit_exceeds_revenue — accounting impossibility")

        # R2 — Positive profit but deeply negative OCF (earnings manipulation)
        if net_profit > 0 and ocf < 0 and abs(ocf) > 0.5 * net_profit:
            flags.append("negative_ocf_with_positive_profit — potential earnings manipulation")

        # R3 — Extreme leverage (D/E > 10)
        if equity > 0 and (total_debt / equity) > 10:
            flags.append(f"extreme_leverage D/E={(total_debt/equity):.1f}x — structural insolvency risk")

        # R4 — Negative equity (insolvency signal)
        if equity < 0:
            flags.append("negative_equity — insolvency risk")

        # R5 — Significant revenue with zero cash flow (revenue quality issue)
        if revenue > 0 and ocf == 0:
            flags.append("revenue_with_zero_ocf — cash conversion anomaly")

        # R6 — Implausibly high EBITDA margin (extraction error or fraud)
        if revenue > 0 and ebitda > 0:
            em = ebitda / revenue
            if em > 0.60:
                flags.append(f"implausible_ebitda_margin={em:.0%} — likely data extraction error or fraud")

        # R7 + R8 — Reconciliation signals (from CAF vs PDF comparison)
        if reconciliation:
            recon_flags = reconciliation.get("fraud_flags", [])
            for f in recon_flags:
                flags.append(f"CAF_RECONCILIATION: {f}")

        # Classify severity
        high_severity = [f for f in flags if any(
            kw in f for kw in [
                "net_profit_exceeds_revenue", "negative_equity",
                "extreme_leverage", "implausible_ebitda",
                "CAF_RECONCILIATION"
            ]
        )]

        if len(flags) >= 3 or len(high_severity) >= 1:
            risk_level = "high"
        elif len(flags) >= 1:
            risk_level = "medium"
        else:
            risk_level = "low"

        logger.info(f"Fraud result: risk={risk_level}  flags={flags}")
        return {
            "fraud_risk":  risk_level,
            "fraud_flags": flags,
        }
