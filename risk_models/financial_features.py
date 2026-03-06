import pandas as pd
import numpy as np
import json
import logging
from typing import Dict, Any

class FinancialFeatureEngineer:
    def __init__(self):
        logging.info("Initializing Financial Feature Engineering Module...")

    def compute_features(self, financial_data: Dict[str, Any]) -> Dict[str, float]:
        """
        Computes financial metrics used for credit risk modeling.
        """
        try:
            revenue = financial_data.get("revenue", 1)
            profit = financial_data.get("profit", 0)
            total_debt = financial_data.get("total_debt", 0)
            assets = financial_data.get("assets", 1)
            # Extracted liabilities or approximated if missing
            liabilities = financial_data.get("liabilities", total_debt)
            
            equity = assets - liabilities if (assets - liabilities) != 0 else 1
            
            debt_equity_ratio = total_debt / equity
            profit_margin = profit / revenue
            
            # Simulated variables for those missing explicit inputs
            revenue_growth = 0.05 
            current_ratio = 1.8
            cash_flow_stability = 0.8
            
            features = {
                "debt_equity_ratio": round(debt_equity_ratio, 2),
                "profit_margin": round(profit_margin, 2),
                "revenue_growth": round(revenue_growth, 2),
                "current_ratio": round(current_ratio, 2),
                "cash_flow_stability": round(cash_flow_stability, 2)
            }
            return features
        except Exception as e:
            logging.error(f"Error computing features: {e}")
            return {}

if __name__ == "__main__":
    engineer = FinancialFeatureEngineer()
    sample_data = {
        "revenue": 85000000,
        "profit": 12000000,
        "total_debt": 42000000,
        "assets": 90000000,
        "liabilities": 62000000
    }
    features = engineer.compute_features(sample_data)
    print(json.dumps(features, indent=2))
