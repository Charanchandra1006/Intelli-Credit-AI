"""
FraudDetectionEngine (Rule-Based Anomaly Detector) — Step 10
Note: Not a trained Random Forest model; deterministic rule engine for financial anomalies.

Rules checked:
  R1   Net profit > Revenue            (accounting impossibility)
  R2   Negative OCF with positive profit (earnings manipulation signal)
  R3   Extreme leverage D/E > 10x      (structural insolvency risk)
  R4   Negative equity                 (insolvency signal)
  R5   Revenue with zero OCF           (cash conversion anomaly)
  R6   EBITDA margin > 60%             (implausibly high — data extraction error or fraud)
  R7/8 Revenue/debt mismatch CAF vs PDF (from reconciliation)
  R9   Multi-source triangulation flags (GST/Bank/BS identity mismatches)
  R10  Circular trading cycles         (transaction graph loops)
  R11  Bank distress                   (cheque bounces >= 2 or high cash-flow risk)
  R12  Governance / CARO default       (auditor default or going-concern disclosure)
  R13  Aggressive YoY revenue spike    (> 150% YoY growth with negative OCF)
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
        triangulation: Optional[Dict[str, Any]] = None,
        gst_analysis: Optional[Dict[str, Any]] = None,
        bank_analysis: Optional[Dict[str, Any]] = None,
        circular_trading: Optional[Dict[str, Any]] = None,
        mca_filings: Optional[Dict[str, Any]] = None,
    ) -> Dict[str, Any]:
        """
        Detect financial anomalies from extracted financials, CAF reconciliation,
        and Phase 4 multi-source triangulation / ledger signals.
        """
        logger.info("Running fraud/anomaly detection...")

        data = financial_data.get("financial_data", financial_data) or {}
        revenue    = float(data.get("revenue")             or 0)
        net_profit = float(data.get("net_profit")          or 0)
        total_debt = float(data.get("total_debt")          or 0)
        equity     = float(data.get("equity")              or 0)
        ocf        = float(data.get("operating_cash_flow") or 0)
        ebitda     = float(data.get("ebitda")              or 0)
        prev_rev   = float(data.get("revenue_prior_year")  or 0)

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
        if revenue > 0 and "operating_cash_flow" in data and data.get("operating_cash_flow") is not None and ocf == 0:
            flags.append("revenue_with_zero_ocf — cash conversion anomaly")

        # R6 — Implausibly high EBITDA margin (extraction error or fraud)
        if revenue > 0 and ebitda > 0:
            em = ebitda / revenue
            if em > 0.60:
                flags.append(f"implausible_ebitda_margin={em:.0%} — likely data extraction error or fraud")

        # R7 + R8 — Reconciliation signals (from CAF vs PDF comparison)
        if reconciliation:
            for f in reconciliation.get("fraud_flags", []):
                flags.append(f"CAF_RECONCILIATION: {f}")

        # R9 — Multi-source triangulation flags (GST vs PDF, Bank Credits vs PDF, BS divergence)
        if gst_analysis and gst_analysis.get("available") and (gst_analysis.get("variance_pct") or 0) > 15:
            flags.append(
                f"TRIANGULATION_GST_MISMATCH: GST turnover diverges {gst_analysis['variance_pct']:.1f}% from audited revenue"
            )
        if triangulation:
            for tf in triangulation.get("flags", []):
                # Avoid duplicating GST/CAF/Circular flags if already added concisely
                if not any(tf[:24] in existing for existing in flags):
                    flags.append(f"TRIANGULATION: {tf}")

        # R10 — Circular trading loops
        if circular_trading and circular_trading.get("available") and (circular_trading.get("cycles_detected") or 0) > 0:
            cyc_path = circular_trading.get("path") or "counterparty cycle"
            flags.append(
                f"CIRCULAR_TRADING: {circular_trading['cycles_detected']} cycle(s) detected ({cyc_path})"
            )

        # R11 — Bank statement distress
        if bank_analysis and bank_analysis.get("available"):
            bounces = int(bank_analysis.get("cheque_bounces") or 0)
            cf_risk = int(bank_analysis.get("cash_flow_risk_score") or 0)
            if bounces >= 2 or cf_risk > 60:
                flags.append(
                    f"BANK_DISTRESS: {bounces} cheque bounce(s), cash-flow risk score {cf_risk}/100"
                )

        # R12 — Statutory CARO default or auditor qualification
        if mca_filings and mca_filings.get("available"):
            if mca_filings.get("caro_default_reported"):
                flags.append("CARO_DEFAULT: Auditor report indicates borrowing repayment default")

        # R13 — Aggressive YoY revenue jump with negative operating cash flow
        if prev_rev > 0 and revenue > 0:
            yoy_growth = (revenue - prev_rev) / prev_rev
            if yoy_growth > 1.5 and ocf < 0:
                flags.append(
                    f"REVENUE_QUALITY_SPIKE: Revenue grew {yoy_growth:.0%} YoY while OCF remained negative"
                )

        # Classify severity
        high_severity = [f for f in flags if any(
            kw in f for kw in [
                "net_profit_exceeds_revenue", "negative_equity",
                "extreme_leverage", "implausible_ebitda",
                "CAF_RECONCILIATION", "CIRCULAR_TRADING",
                "TRIANGULATION_GST_MISMATCH", "CARO_DEFAULT",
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
