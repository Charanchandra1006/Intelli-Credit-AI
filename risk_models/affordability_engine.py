"""
risk_models/affordability_engine.py
Loan Affordability & Data Reconciliation Engine

Phase 1: Reconcile declared_revenue (CAF) vs PDF-extracted revenue
Phase 2: EMI / DSCR calculation
Phase 3: LTV (Loan-to-Value)
Phase 4: Leverage simulation (D/EBITDA post-loan)
Phase 5: Final credit decision
"""
import math
import logging
from typing import Dict, Any

logger = logging.getLogger(__name__)


class AffordabilityEngine:

    # ── Phase 1: Data Reconciliation ──────────────────────────────────────
    def reconcile(
        self,
        caf_data: Dict[str, Any],
        pdf_financials: Dict[str, Any]
    ) -> Dict[str, Any]:
        """
        Compare CAF-declared values against PDF-extracted values.
        Returns reconciliation table + mismatch flags.
        """
        declared_revenue = float(caf_data.get("declared_revenue") or 0)
        extracted_revenue = float(pdf_financials.get("revenue") or 0)
        extracted_debt = float(pdf_financials.get("total_debt") or 0)
        declared_debt = float(caf_data.get("declared_debt") or 0)

        items = []
        fraud_flags = []
        fraud_level = "LOW"

        # Revenue comparison
        rev_diff, rev_status, rev_flag = self._compare_field(
            "Revenue", declared_revenue, extracted_revenue, threshold=0.10
        )
        items.append(rev_diff)
        if rev_flag:
            fraud_flags.append(f"Revenue mismatch: CAF {declared_revenue:,.0f} vs PDF {extracted_revenue:,.0f} ({rev_diff['difference_pct']})")
            fraud_level = "HIGH"

        # Debt comparison (if declared)
        if declared_debt > 0:
            debt_diff, debt_status, debt_flag = self._compare_field(
                "Total Debt", declared_debt, extracted_debt, threshold=0.15
            )
            items.append(debt_diff)
            if debt_flag:
                fraud_flags.append(f"Debt mismatch: CAF {declared_debt:,.0f} vs PDF {extracted_debt:,.0f}")
                fraud_level = "HIGH" if fraud_level != "HIGH" else fraud_level
        elif extracted_debt > 0:
            # Debt not declared but PDF shows debt
            items.append({
                "field": "Total Debt",
                "caf_value": 0,
                "pdf_value": extracted_debt,
                "difference_pct": "UNDISCLOSED",
                "status": "FLAG",
            })
            fraud_flags.append(f"Debt undisclosed in CAF but PDF shows ₹{extracted_debt:,.0f}")
            fraud_level = "HIGH"

        if not fraud_flags:
            if any(i["status"] == "WARNING" for i in items):
                fraud_level = "MEDIUM"

        logger.info(f"[Affordability] Reconciliation complete. Fraud level: {fraud_level}")
        return {
            "items": items,
            "fraud_flags": fraud_flags,
            "fraud_level": fraud_level,
        }

    def _compare_field(self, name: str, caf_val: float, pdf_val: float, threshold: float):
        if pdf_val == 0:
            status = "UNAVAILABLE"
            diff_pct = "N/A"
            flagged = False
        else:
            diff = abs(caf_val - pdf_val) / pdf_val
            pct = (caf_val - pdf_val) / pdf_val * 100
            diff_pct = f"{pct:+.1f}%"
            if diff > threshold:
                status = "FLAG"
                flagged = True
            elif diff > threshold / 2:
                status = "WARNING"
                flagged = False
            else:
                status = "OK"
                flagged = False

        return {
            "field": name,
            "caf_value": caf_val,
            "pdf_value": pdf_val,
            "difference_pct": diff_pct,
            "status": status,
        }, status, flagged if pdf_val != 0 else False

    # ── Phase 2: EMI & DSCR ───────────────────────────────────────────────
    def compute_affordability(
        self,
        caf_data: Dict[str, Any],
        pdf_financials: Dict[str, Any]
    ) -> Dict[str, Any]:
        """
        Computes EMI, annual debt service, DSCR, LTV, and D/EBITDA.
        """
        loan_amount    = float(caf_data.get("requested_loan_amount") or 0)
        tenure_months  = max(float(caf_data.get("tenure_months") or 60), 1)
        annual_rate    = float(caf_data.get("interest_rate_percent") or 10)
        collateral     = float(caf_data.get("collateral_value") or 0)

        ebitda         = float(pdf_financials.get("ebitda") or 0)
        net_profit     = float(pdf_financials.get("net_profit") or 0)
        if ebitda <= 0 and net_profit > 0:
            ebitda = net_profit * 1.3  # proxy when EBITDA is not separately itemized
        existing_debt     = float(pdf_financials.get("total_debt") or 0)
        interest_expense  = float(pdf_financials.get("interest_expense") or 0)

        # EMI for requested loan
        monthly_rate = annual_rate / 100 / 12
        if monthly_rate > 0:
            emi = loan_amount * monthly_rate * math.pow(1 + monthly_rate, tenure_months) / \
                  (math.pow(1 + monthly_rate, tenure_months) - 1)
        else:
            emi = loan_amount / tenure_months

        new_loan_ads = emi * 12
        existing_interest = interest_expense if interest_expense > 0 else (existing_debt * 0.09 if existing_debt > 0 else 0.0)
        annual_debt_service = new_loan_ads + existing_interest

        # DSCR (includes existing debt interest service alongside requested loan ADS)
        if annual_debt_service > 0 and ebitda > 0:
            dscr = ebitda / annual_debt_service
        else:
            dscr = 0

        # DSCR rating
        if dscr >= 1.5:
            dscr_status = "SAFE"
        elif dscr >= 1.2:
            dscr_status = "MODERATE"
        elif dscr >= 1.0:
            dscr_status = "RISKY"
        else:
            dscr_status = "REJECT"

        # LTV
        if collateral > 0:
            ltv = loan_amount / collateral
            if ltv < 0.60:
                ltv_status = "SAFE"
            elif ltv <= 0.80:
                ltv_status = "MODERATE"
            else:
                ltv_status = "HIGH RISK"
        else:
            ltv = 0.0
            ltv_status = "UNSECURED"

        # Leverage simulation
        debt_after_loan = existing_debt + loan_amount
        debt_to_ebitda = (debt_after_loan / ebitda) if ebitda > 0 else 0

        logger.info(
            f"[Affordability] EMI={emi:.0f} DSCR={dscr:.2f}({dscr_status}) "
            f"LTV={ltv:.2f}({ltv_status}) D/EBITDA={debt_to_ebitda:.2f}"
        )

        return {
            "emi": round(emi, 2),
            "new_loan_annual_debt_service": round(new_loan_ads, 2),
            "existing_interest_service": round(existing_interest, 2),
            "annual_debt_service": round(annual_debt_service, 2),
            "dscr": round(dscr, 4),
            "dscr_status": dscr_status,
            "ltv": round(ltv, 4),
            "ltv_status": ltv_status,
            "debt_after_loan": round(debt_after_loan, 2),
            "debt_to_ebitda": round(debt_to_ebitda, 4),
        }

    # ── Phase 5: Final Credit Decision ────────────────────────────────────
    def final_decision(
        self,
        reconciliation: Dict[str, Any],
        affordability: Dict[str, Any],
        existing_risk_score: int,
        existing_fraud_risk: str,
    ) -> Dict[str, Any]:
        """
        Combines DSCR, LTV, fraud flags, D/EBITDA and existing pipeline
        scores into a single APPROVE / CONDITIONAL / REJECT decision.
        """
        dscr_status   = affordability.get("dscr_status", "RISKY")
        ltv_status    = affordability.get("ltv_status", "HIGH RISK")
        fraud_level   = reconciliation.get("fraud_level", "LOW")
        d_ebitda      = affordability.get("debt_to_ebitda", 0)
        fraud_risk    = (existing_fraud_risk or "").upper()

        reject_reasons = []
        conditional_reasons = []

        # Hard rejects
        if existing_risk_score > 70:
            reject_reasons.append(f"Risk score {existing_risk_score}/100 exceeds lending threshold")
        if dscr_status == "REJECT":
            reject_reasons.append(f"DSCR={affordability.get('dscr', 0):.2f} < 1.0 (loan unserviceable)")
        if fraud_level == "HIGH":
            reject_reasons.append("High-risk data mismatch between CAF and Annual Report")
        if fraud_risk == "HIGH":
            reject_reasons.append("Fraud risk flags detected in pipeline")
        if ltv_status == "HIGH RISK" and dscr_status in ("RISKY", "REJECT"):
            reject_reasons.append(f"LTV={affordability.get('ltv', 0):.0%} and low DSCR — double risk")
        if d_ebitda > 7:
            reject_reasons.append(f"Post-loan Debt/EBITDA={d_ebitda:.1f}x (>7x threshold)")

        # Conditional
        if not reject_reasons:
            if dscr_status in ("MODERATE", "RISKY"):
                conditional_reasons.append(f"DSCR={affordability.get('dscr', 0):.2f} — moderate serviceability")
            if fraud_risk == "MEDIUM":
                conditional_reasons.append("Medium fraud signal — additional documentation required")
            if fraud_level == "MEDIUM":
                conditional_reasons.append("Minor revenue variance between CAF and Annual Report")
            if ltv_status == "MODERATE":
                conditional_reasons.append(f"LTV={affordability.get('ltv', 0):.0%} — additional collateral recommended")
            elif ltv_status == "HIGH RISK":
                conditional_reasons.append(f"LTV={affordability.get('ltv', 0):.0%} (>80%) — additional collateral required")
            elif ltv_status == "UNSECURED":
                conditional_reasons.append("No collateral provided — unsecured facility or collateral valuation required")
            if existing_risk_score >= 50:
                conditional_reasons.append(f"Risk score {existing_risk_score}/100 — elevated risk profile")
            if d_ebitda > 4:
                conditional_reasons.append(f"Post-loan Debt/EBITDA={d_ebitda:.1f}x — monitor leverage")

        if reject_reasons:
            decision = "REJECT"
            rationale = "; ".join(reject_reasons)
        elif conditional_reasons:
            decision = "CONDITIONAL APPROVAL"
            rationale = "; ".join(conditional_reasons)
        else:
            decision = "APPROVE"
            rationale = "All credit parameters within acceptable thresholds"

        logger.info(f"[Affordability] Decision: {decision}")
        return {
            "fraud_flag": fraud_level,
            "dscr": affordability.get("dscr"),
            "dscr_status": dscr_status,
            "ltv": affordability.get("ltv"),
            "ltv_status": ltv_status,
            "debt_to_ebitda": d_ebitda,
            "credit_decision": decision,
            "decision_rationale": rationale,
        }
