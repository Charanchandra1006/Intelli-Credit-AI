"""
ModelExplainer (Rule-Based Risk Factor Explainer) — Step 11
Note: Not a trained SHAP explainer; derives human-readable risk factor labels
from extracted financial ratios.
"""
import logging
from typing import Dict, Any, List

logger = logging.getLogger(__name__)


class ModelExplainer:
    def __init__(self):
        logger.info("Initializing Rule-Based Risk Factor Explainer...")

    def explain_prediction(self, ratios: Dict[str, Any], risk_score: int) -> Dict[str, Any]:
        """
        Derives top risk factors from actual financial ratios.
        No synthetic/hardcoded explanations.
        """
        logger.info("Generating human-readable risk factor explanations...")

        factors: List[Dict[str, Any]] = []

        d2e = ratios.get("debt_to_equity")
        pm = ratios.get("profit_margin")
        cfc = ratios.get("cash_flow_coverage")
        ic = ratios.get("interest_coverage")

        # Score each driver by impact magnitude
        if d2e is not None:
            if d2e > 1.5:
                factors.append({"feature": "debt_to_equity", "value": round(d2e, 2),
                                 "impact": "high", "direction": "negative",
                                 "label": f"High Debt-to-Equity ratio ({round(d2e,2)}x) increases default exposure"})
            elif d2e < 0.5:
                factors.append({"feature": "debt_to_equity", "value": round(d2e, 2),
                                 "impact": "low", "direction": "positive",
                                 "label": f"Low Debt-to-Equity ratio ({round(d2e,2)}x) indicates conservative leverage"})

        if pm is not None:
            if pm < 0:
                factors.append({"feature": "profit_margin", "value": round(pm * 100, 2),
                                 "impact": "high", "direction": "negative",
                                 "label": f"Negative profit margin ({round(pm*100,2)}%) signals operational losses"})
            elif pm < 0.05:
                factors.append({"feature": "profit_margin", "value": round(pm * 100, 2),
                                 "impact": "medium", "direction": "negative",
                                 "label": f"Thin profit margin ({round(pm*100,2)}%) limits debt servicing capacity"})
            elif pm > 0.15:
                factors.append({"feature": "profit_margin", "value": round(pm * 100, 2),
                                 "impact": "low", "direction": "positive",
                                 "label": f"Strong profit margin ({round(pm*100,2)}%) supports creditworthiness"})

        if cfc is not None:
            if cfc < 0:
                factors.append({"feature": "cash_flow_coverage", "value": round(cfc, 4),
                                 "impact": "high", "direction": "negative",
                                 "label": "Negative operating cash flow raises liquidity concerns"})
            elif cfc > 0.2:
                factors.append({"feature": "cash_flow_coverage", "value": round(cfc, 4),
                                 "impact": "low", "direction": "positive",
                                 "label": f"Cash flow coverage ({round(cfc,2)}x) is adequate for debt obligations"})

        if ic is not None:
            if 0 < ic < 1.5:
                factors.append({"feature": "interest_coverage", "value": round(ic, 2),
                                 "impact": "high", "direction": "negative",
                                 "label": f"Low interest coverage ({round(ic,2)}x) raises debt servicing risk"})
            elif ic > 5:
                factors.append({"feature": "interest_coverage", "value": round(ic, 2),
                                 "impact": "low", "direction": "positive",
                                 "label": f"Strong interest coverage ({round(ic,2)}x) demonstrates repayment comfort"})

        # Fallback if all ratios are edge-case zero
        if not factors:
            factors.append({"feature": "overall", "value": risk_score,
                             "impact": "medium", "direction": "neutral",
                             "label": "Risk assessment based on available financial data"})

        top_labels = [f["label"] for f in factors[:5]]

        # Build human narrative
        positive = [f for f in factors if f["direction"] == "positive"]
        negative = [f for f in factors if f["direction"] == "negative"]

        if negative:
            narrative = f"The primary risk drivers are: {', '.join([f['label'] for f in negative[:2]])}. "
        else:
            narrative = "No significant negative risk drivers detected. "
        if positive:
            narrative += f"Mitigating factors include: {', '.join([f['label'] for f in positive[:2]])}."

        logger.info(f"Explanation generated with {len(factors)} drivers.")
        return {
            "top_risk_factors": top_labels,
            "risk_drivers": factors,
            "human_format": narrative
        }
