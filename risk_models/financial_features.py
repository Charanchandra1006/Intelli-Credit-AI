"""
FinancialFeatureEngineer
Lightweight feature vector computation for fraud detection.
Operates on real extracted values only.
"""
import logging
from typing import Dict, Any

logger = logging.getLogger(__name__)


class FinancialFeatureEngineer:
    def __init__(self):
        logger.info("Initializing Financial Feature Engineer...")

    def compute_features(self, financial_data: Dict[str, Any]) -> Dict[str, float]:
        """
        Computes a lightweight feature vector from extracted financial data.
        Used as input to fraud detection and compatibility layer.
        """
        data = financial_data.get("financial_data", financial_data)

        revenue = float(data.get("revenue") or 1)
        net_profit = float(data.get("net_profit") or 0)
        total_debt = float(data.get("total_debt") or 0)
        equity = float(data.get("equity") or 1)
        ocf = float(data.get("operating_cash_flow") or 0)

        profit_margin = net_profit / revenue if revenue else 0
        debt_equity_ratio = total_debt / equity if equity else 0
        ocf_margin = ocf / revenue if revenue else 0

        features = {
            "revenue": revenue,
            "net_profit": net_profit,
            "total_debt": total_debt,
            "equity": equity,
            "operating_cash_flow": ocf,
            "profit_margin": round(profit_margin, 4),
            "debt_equity_ratio": round(debt_equity_ratio, 4),
            "ocf_margin": round(ocf_margin, 4),
        }
        logger.info(f"Feature vector computed: {features}")
        return features
