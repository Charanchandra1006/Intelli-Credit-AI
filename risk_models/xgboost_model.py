"""
CreditRiskModel (XGBoost-style deterministic scoring) — Step 9
Inputs: financial ratios, affordability metrics (DSCR/LTV/D-EBITDA),
        external intelligence, corporate graph, reconciliation flags.
Output: risk_score (0–100), credit_rating (AAA–D), default_probability.
"""
import logging
from typing import Dict, Any

logger = logging.getLogger(__name__)

# Credit rating thresholds
RATING_BANDS = [
    (25,  "AAA", 0.001),
    (33,  "AA",  0.0012),
    (42,  "A",   0.0015),
    (52,  "BBB", 0.002),
    (63,  "BB",  0.0025),
    (74,  "B",   0.003),
    (85,  "CCC", 0.004),
    (101, "D",   0.005),
]


class CreditRiskModel:

    def __init__(self):
        logger.info("Initializing Credit Risk Model (XGBoost deterministic layer)...")

    def predict_risk(
        self,
        ratios: Dict[str, Any],
        trends: Dict[str, Any],
        intelligence: Dict[str, Any],
        graph: Dict[str, Any],
    ) -> Dict[str, Any]:
        """
        Deterministic scoring from real extracted inputs.

        Ratio keys used:
          debt_to_equity, profit_margin, cash_flow_coverage,
          interest_coverage, ebitda_margin, roe,
          dscr, ltv, post_loan_de,          ← from affordability engine
          recon_fraud_level                  ← from reconciliation engine
        """
        logger.info("Computing credit risk score...")
        score = 40  # neutral baseline

        # ── 1. LEVERAGE ──────────────────────────────────────────────────────
        d2e = float(ratios.get("debt_to_equity") or 0)
        if d2e == 0:
            score -= 18    # debt-free — strong positive
        elif d2e <= 0.5:
            score -= 8
        elif d2e <= 1.5:
            score += 0     # neutral
        elif d2e <= 3.0:
            score += 10
        else:
            score += 20

        # ── 2. PROFITABILITY ─────────────────────────────────────────────────
        pm = float(ratios.get("profit_margin") or 0)
        if pm < 0:
            score += 20
        elif pm < 0.03:
            score += 12
        elif pm < 0.08:
            score += 5
        elif pm > 0.20:
            score -= 10
        elif pm > 0.12:
            score -= 5

        # ── 3. CASH FLOW COVERAGE ────────────────────────────────────────────
        cfc = float(ratios.get("cash_flow_coverage") or 0)
        if cfc < 0:
            score += 15
        elif cfc > 0.25:
            score -= 5

        # ── 4. INTEREST COVERAGE ─────────────────────────────────────────────
        ic = float(ratios.get("interest_coverage") or 0)
        if ic > 0:
            if ic < 1.0:
                score += 20
            elif ic < 1.5:
                score += 12
            elif ic < 3.0:
                score += 5
            elif ic > 8.0:
                score -= 8

        # ── 5. EBITDA MARGIN ─────────────────────────────────────────────────
        em = float(ratios.get("ebitda_margin") or 0)
        if em > 0.30:
            score -= 5
        elif em < 0.05:
            score += 8

        # ── 6. DSCR (if CAF mode) ────────────────────────────────────────────
        dscr = float(ratios.get("dscr") or 0)
        if dscr > 0:
            if dscr >= 1.5:
                score -= 8
            elif dscr >= 1.2:
                score -= 3
            elif dscr >= 1.0:
                score += 8
            else:
                score += 20   # unserviceable

        # ── 7. LTV (if CAF mode) ─────────────────────────────────────────────
        ltv = float(ratios.get("ltv") or 0)
        if ltv > 0:
            if ltv < 0.60:
                score -= 5
            elif ltv < 0.80:
                score += 3
            else:
                score += 12

        # ── 8. POST-LOAN D/EBITDA (if CAF mode) ─────────────────────────────
        de = float(ratios.get("post_loan_de") or 0)
        if de > 0:
            if de > 7:
                score += 15
            elif de > 5:
                score += 8
            elif de > 3:
                score += 3

        # ── 9. RECONCILIATION FLAG (if CAF mode) ─────────────────────────────
        recon = str(ratios.get("recon_fraud_level") or "LOW").upper()
        if recon == "HIGH":
            score += 15
        elif recon == "MEDIUM":
            score += 5

        # ── 10. EXTERNAL INTELLIGENCE ────────────────────────────────────────
        sector_risk  = str(intelligence.get("sector_risk") or "low").lower()
        reputation   = float(intelligence.get("reputation_score") or 100)
        litigation   = int(intelligence.get("litigation_cases") or 0)
        neg_news     = int(intelligence.get("negative_news_count") or 0)

        if sector_risk == "high":
            score += 10
        elif sector_risk == "moderate":
            score += 5

        if reputation < 60:
            score += 10
        elif reputation > 85:
            score -= 3

        if litigation > 3:
            score += 12
        elif litigation > 0:
            score += 6

        if neg_news > 10:
            score += 8
        elif neg_news > 5:
            score += 4

        # ── 11. CORPORATE GRAPH ──────────────────────────────────────────────
        director_flags = int(graph.get("director_risk_flags") or 0)
        related_party  = int(graph.get("related_party_transactions") or 0)
        if director_flags > 0:
            score += 5
        if related_party > 3:
            score += 5

        # Clamp 0–100
        risk_score = int(min(max(score, 0), 100))

        # Map to rating
        rating = "D"
        default_prob = round(risk_score * 0.005, 4)
        for ceiling, band_rating, base_rate in RATING_BANDS:
            if risk_score < ceiling:
                rating = band_rating
                default_prob = round(risk_score * base_rate, 4)
                break

        logger.info(f"Risk score={risk_score}  rating={rating}  default_prob={default_prob}")
        return {
            "risk_score":          risk_score,
            "default_probability": default_prob,
            "credit_rating":       rating,
        }
