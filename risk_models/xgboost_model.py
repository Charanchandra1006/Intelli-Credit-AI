"""
CreditRiskModel (XGBoost-style) — Step 6
Uses real extracted financial ratios + external intelligence + graph data.
Deterministic scoring. No synthetic defaults.
"""
import logging
from typing import Dict, Any

logger = logging.getLogger(__name__)


class CreditRiskModel:
    def __init__(self):
        logger.info("Initializing Credit Risk Model (XGBoost logic layer)...")

    def predict_risk(self,
                     ratios: Dict[str, Any],
                     trends: Dict[str, Any],
                     intelligence: Dict[str, Any],
                     graph: Dict[str, Any]) -> Dict[str, Any]:
        """
        Computes risk score deterministically from real inputs.
        Outputs:
          risk_score (0–100, higher = riskier)
          default_probability
          credit_rating
        """
        logger.info("Computing XGBoost-style credit risk score...")
        logger.info(f"Risk model inputs — ratios: {ratios}, intelligence: {intelligence}, trends: {trends}")

        score = 40  # neutral baseline

        # --- Debt-to-Equity (higher leverage = higher risk) ---
        d2e = ratios.get("debt_to_equity", 0)
        if d2e == 0:
            score -= 20   # Debt-free company — major positive signal
        elif d2e > 3.0:
            score += 20
        elif d2e > 1.5:
            score += 10
        elif d2e < 0.5:
            score -= 10

        # --- Profit Margin (lower margin = higher risk) ---
        pm = ratios.get("profit_margin", 0)
        if pm < 0:
            score += 20
        elif pm < 0.05:
            score += 10
        elif pm > 0.20:
            score -= 10

        # --- Cash Flow Coverage (negative OCF is a red flag) ---
        cfc = ratios.get("cash_flow_coverage", 0)
        if cfc < 0:
            score += 15
        elif cfc > 0.2:
            score -= 5

        # --- Interest Coverage (below 1.5x = distress signal) ---
        ic = ratios.get("interest_coverage", 0)
        if ic > 0 and ic < 1.5:
            score += 15
        elif ic > 5:
            score -= 5

        # --- External Intelligence ---
        sector_risk = intelligence.get("sector_risk", "low")
        reputation = intelligence.get("reputation_score", 100)
        litigation = intelligence.get("litigation_cases", 0)

        if sector_risk == "high":
            score += 10
        elif sector_risk == "moderate":
            score += 5

        if reputation < 60:
            score += 10
        if litigation > 2:
            score += 10
        elif litigation > 0:
            score += 5

        # --- Corporate Graph Risk ---
        director_flags = graph.get("director_risk_flags", 0)
        if director_flags > 0:
            score += 5

        # Clamp
        risk_score = min(max(int(score), 0), 100)

        # Map to default probability and credit rating
        if risk_score <= 25:
            default_prob = round(risk_score * 0.001, 4)
            rating = "AAA"
        elif risk_score <= 35:
            default_prob = round(risk_score * 0.0012, 4)
            rating = "AA"
        elif risk_score <= 45:
            default_prob = round(risk_score * 0.0015, 4)
            rating = "A"
        elif risk_score <= 55:
            default_prob = round(risk_score * 0.002, 4)
            rating = "BBB"
        elif risk_score <= 65:
            default_prob = round(risk_score * 0.0025, 4)
            rating = "BB"
        elif risk_score <= 75:
            default_prob = round(risk_score * 0.003, 4)
            rating = "B"
        elif risk_score <= 85:
            default_prob = round(risk_score * 0.004, 4)
            rating = "CCC"
        else:
            default_prob = round(risk_score * 0.005, 4)
            rating = "D"

        logger.info(f"Risk score: {risk_score}, Rating: {rating}, Default prob: {default_prob}")
        return {
            "risk_score": risk_score,
            "default_probability": default_prob,
            "credit_rating": rating
        }
