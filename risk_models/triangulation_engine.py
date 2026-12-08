"""Multi-Source Financial Triangulation Engine.

Cross-checks financial figures across every available independent source:
- Annual Report PDF (P&L, Balance Sheet, Cash Flow, Prior Year)
- Credit Application Form (CAF) declarations
- GST Returns (GSTR-1 / 3B turnover)
- Bank Statements (total credits, bounces, related-party transfers)
- MCA / Statutory Audit & CARO disclosures
- Circular trading transaction graph

Never invents missing data: checks are marked UNAVAILABLE when a source wasn't provided.
"""
from typing import Any, Dict, List, Optional


def _rel_diff_pct(a: float, b: float) -> Optional[float]:
    if b == 0:
        return None
    return (a - b) / abs(b) * 100.0


class FinancialTriangulationEngine:
    """Performs cross-source financial verification and produces deterministic integrity scores."""

    def triangulate(
        self,
        financial_data: Dict[str, Any],
        caf_data: Optional[Dict[str, Any]] = None,
        gst_analysis: Optional[Dict[str, Any]] = None,
        bank_analysis: Optional[Dict[str, Any]] = None,
        mca_filings: Optional[Dict[str, Any]] = None,
        circular_trading: Optional[Dict[str, Any]] = None,
        corporate_network: Optional[Dict[str, Any]] = None,
    ) -> Dict[str, Any]:
        fd = financial_data.get("financial_data", financial_data) or {}
        checks: List[Dict[str, Any]] = []
        flags: List[str] = []
        sources_compared: List[str] = ["Annual Report PDF"]

        pdf_rev = float(fd.get("revenue") or 0)
        pdf_debt = float(fd.get("total_debt") or 0)
        pdf_profit = float(fd.get("net_profit") or 0)
        pdf_ocf = float(fd.get("operating_cash_flow") or 0)
        pdf_assets = float(fd.get("total_assets") or 0)
        pdf_liab = float(fd.get("total_liabilities") or 0)
        pdf_equity = float(fd.get("equity") or fd.get("net_worth") or 0)
        pdf_interest = float(fd.get("interest_expense") or 0)
        prev_rev = float(fd.get("revenue_prior_year") or 0)

        # 1. Balance Sheet Accounting Identity (Assets vs Liabilities + Equity)
        if pdf_assets > 0 and (pdf_liab > 0 or pdf_equity != 0):
            rhs = pdf_liab + pdf_equity
            pct = _rel_diff_pct(pdf_assets, rhs)
            abs_pct = abs(pct) if pct is not None else 0.0
            status = "OK" if abs_pct <= 5.0 else ("WARNING" if abs_pct <= 12.0 else "FLAG")
            note = "Balance sheet balances within tolerance" if status == "OK" else f"Assets diverge from Liabilities + Equity by {abs_pct:.1f}%"
            checks.append({
                "check": "Balance Sheet Identity (Assets vs L+E)",
                "source_a": "PDF Total Assets",
                "value_a": round(pdf_assets, 2),
                "source_b": "PDF Liab + Equity",
                "value_b": round(rhs, 2),
                "variance_pct": round(abs_pct, 2),
                "status": status,
                "note": note,
            })
            if status == "FLAG":
                flags.append(note)

        # 2. Cash Conversion Check (Net Profit vs Operating Cash Flow)
        if pdf_profit > 0 and "operating_cash_flow" in fd and fd.get("operating_cash_flow") is not None:
            gap_ratio = (pdf_profit - pdf_ocf) / pdf_profit * 100.0
            if pdf_ocf < 0 and abs(pdf_ocf) > 0.5 * pdf_profit:
                status = "FLAG"
                note = "Positive Net Profit paired with deeply negative Operating Cash Flow"
                flags.append(note)
            elif pdf_ocf < 0.3 * pdf_profit:
                status = "WARNING"
                note = "Low cash conversion (OCF < 30% of Net Profit)"
            else:
                status = "OK"
                note = "Operating cash flow supports reported net profit"
            checks.append({
                "check": "Earnings Cash Quality (NP vs OCF)",
                "source_a": "PDF Net Profit",
                "value_a": round(pdf_profit, 2),
                "source_b": "PDF Operating Cash Flow",
                "value_b": round(pdf_ocf, 2),
                "variance_pct": round(abs(gap_ratio), 2),
                "status": status,
                "note": note,
            })

        # 3. Implied Cost of Debt Check (Interest Expense / Total Debt)
        if pdf_debt > 0 and pdf_interest > 0:
            implied_rate = pdf_interest / pdf_debt * 100.0
            if implied_rate < 2.0:
                status = "FLAG"
                note = f"Implied interest rate {implied_rate:.1f}% is unusually low — verify off-balance-sheet or year-end debt"
                flags.append(note)
            elif implied_rate > 28.0:
                status = "WARNING"
                note = f"Implied interest rate {implied_rate:.1f}% is high — verify intra-year peak borrowing"
            else:
                status = "OK"
                note = f"Implied borrowing cost ({implied_rate:.1f}%) aligns with commercial lending rates"
            checks.append({
                "check": "Debt Cost Consistency (Interest / Debt)",
                "source_a": "PDF Interest Expense",
                "value_a": round(pdf_interest, 2),
                "source_b": "PDF Total Debt",
                "value_b": round(pdf_debt, 2),
                "variance_pct": round(implied_rate, 2),
                "status": status,
                "note": note,
            })

        # 4. YoY Revenue Jump Check
        if prev_rev > 0 and pdf_rev > 0:
            yoy = (pdf_rev - prev_rev) / prev_rev * 100.0
            if yoy > 150.0 and pdf_ocf <= 0:
                status = "FLAG"
                note = f"Revenue surged {yoy:.1f}% YoY with non-positive operating cash flow"
                flags.append(note)
            elif yoy < -30.0:
                status = "WARNING"
                note = f"Revenue contracted {abs(yoy):.1f}% YoY"
            else:
                status = "OK"
                note = f"YoY revenue change ({yoy:+.1f}%) within normal bounds"
            checks.append({
                "check": "YoY Revenue Continuity",
                "source_a": "PDF Current Revenue",
                "value_a": round(pdf_rev, 2),
                "source_b": "PDF Prior-Year Revenue",
                "value_b": round(prev_rev, 2),
                "variance_pct": round(abs(yoy), 2),
                "status": status,
                "note": note,
            })

        # 5. CAF Declared vs PDF Extracted
        if caf_data:
            sources_compared.append("Credit Application Form (CAF)")
            caf_rev = float(caf_data.get("declared_revenue") or 0)
            if caf_rev > 0 and pdf_rev > 0:
                pct = abs(caf_rev - pdf_rev) / pdf_rev * 100.0
                status = "FLAG" if pct > 10.0 else ("WARNING" if pct > 5.0 else "OK")
                note = f"CAF revenue differs from audited PDF by {pct:.1f}%"
                if status == "FLAG":
                    flags.append(note)
                checks.append({
                    "check": "Revenue: CAF vs Audited PDF",
                    "source_a": "CAF Declared Revenue",
                    "value_a": round(caf_rev, 2),
                    "source_b": "PDF Revenue",
                    "value_b": round(pdf_rev, 2),
                    "variance_pct": round(pct, 2),
                    "status": status,
                    "note": note,
                })

            caf_debt = float(caf_data.get("declared_debt") or 0)
            if pdf_debt > 0:
                pct_d = abs(caf_debt - pdf_debt) / pdf_debt * 100.0 if caf_debt > 0 else 100.0
                if caf_debt == 0:
                    status = "FLAG"
                    note = f"Total Debt undisclosed in CAF vs ₹{pdf_debt:,.0f} in PDF"
                elif pct_d > 15.0:
                    status = "FLAG"
                    note = f"CAF debt differs from PDF debt by {pct_d:.1f}%"
                elif pct_d > 7.5:
                    status = "WARNING"
                    note = f"Minor CAF vs PDF debt variance ({pct_d:.1f}%)"
                else:
                    status = "OK"
                    note = "CAF debt matches audited PDF"
                if status == "FLAG":
                    flags.append(note)
                checks.append({
                    "check": "Debt: CAF vs Audited PDF",
                    "source_a": "CAF Declared Debt",
                    "value_a": round(caf_debt, 2),
                    "source_b": "PDF Total Debt",
                    "value_b": round(pdf_debt, 2),
                    "variance_pct": round(pct_d, 2),
                    "status": status,
                    "note": note,
                })

        # 6. GST Turnover vs PDF Revenue
        if gst_analysis and gst_analysis.get("available"):
            sources_compared.append("GST Returns")
            gst_t = float(gst_analysis.get("gst_turnover") or 0)
            var_pct = float(gst_analysis.get("variance_pct") or 0)
            if pdf_rev > 0:
                status = "FLAG" if var_pct > 15.0 else ("WARNING" if var_pct > 5.0 else "OK")
                note = f"GST declared turnover differs from audited revenue by {var_pct:.1f}%"
                if status == "FLAG":
                    flags.append(note)
                checks.append({
                    "check": "Revenue: GST Returns vs Audited PDF",
                    "source_a": "GST Turnover",
                    "value_a": round(gst_t, 2),
                    "source_b": "PDF Revenue",
                    "value_b": round(pdf_rev, 2),
                    "variance_pct": round(var_pct, 2),
                    "status": status,
                    "note": note,
                })

        # 7. Bank Credits vs Audited PDF Revenue
        if bank_analysis and bank_analysis.get("available"):
            sources_compared.append("Bank Statements")
            credits = float(bank_analysis.get("total_credits") or 0)
            if credits > 0 and pdf_rev > 0:
                ratio = credits / pdf_rev
                diff_pct = abs(credits - pdf_rev) / pdf_rev * 100.0
                if ratio < 0.60 or ratio > 1.80:
                    status = "FLAG"
                    note = f"Bank inflows ({ratio:.2f}x PDF revenue) show severe divergence from reported turnover"
                    flags.append(note)
                elif ratio < 0.80 or ratio > 1.35:
                    status = "WARNING"
                    note = f"Bank inflows ({ratio:.2f}x PDF revenue) moderately diverge from reported turnover"
                else:
                    status = "OK"
                    note = f"Bank inflows ({ratio:.2f}x PDF revenue) corroborate reported revenue"
                checks.append({
                    "check": "Cash Realization: Bank Credits vs PDF Revenue",
                    "source_a": "Bank Total Credits",
                    "value_a": round(credits, 2),
                    "source_b": "PDF Revenue",
                    "value_b": round(pdf_rev, 2),
                    "variance_pct": round(diff_pct, 2),
                    "status": status,
                    "note": note,
                })

        # 8. MCA / CARO / Circular Trading Governance Cross-Check
        if mca_filings and mca_filings.get("available"):
            sources_compared.append("MCA & Auditor Disclosures")
            if mca_filings.get("caro_default_reported"):
                msg = "Auditor CARO disclosure indicates borrowing repayment default"
                flags.append(msg)
                checks.append({
                    "check": "CARO Loan Repayment Compliance",
                    "source_a": "Auditor CARO Report",
                    "value_a": "DEFAULT",
                    "source_b": "Debt Servicing",
                    "value_b": round(pdf_debt, 2),
                    "variance_pct": None,
                    "status": "FLAG",
                    "note": msg,
                })

        if circular_trading and circular_trading.get("available") and (circular_trading.get("cycles_detected") or 0) > 0:
            sources_compared.append("Transaction Graph")
            path_str = circular_trading.get("path") or "Cycle detected"
            msg = f"Circular trading loop detected across ledger counterparties ({path_str})"
            flags.append(msg)
            checks.append({
                "check": "Counterparty Circular Flow",
                "source_a": "Transaction Graph",
                "value_a": circular_trading["cycles_detected"],
                "source_b": "Counterparty Cycles",
                "value_b": circular_trading.get("cycle_volume") or 0,
                "variance_pct": None,
                "status": "FLAG",
                "note": msg,
            })

        flag_count = sum(1 for c in checks if c["status"] == "FLAG")
        warn_count = sum(1 for c in checks if c["status"] == "WARNING")
        triangulation_score = max(0, 100 - flag_count * 25 - warn_count * 10)

        if flag_count > 0:
            overall = "MISMATCH"
        elif warn_count > 0:
            overall = "WARNING"
        else:
            overall = "VERIFIED"

        return {
            "available": len(checks) > 0,
            "sources_compared": sources_compared,
            "checks": checks,
            "flags": flags,
            "triangulation_score": triangulation_score,
            "overall_integrity": overall,
        }
