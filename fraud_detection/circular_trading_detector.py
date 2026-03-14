class CircularTradingDetector:
    def detect(self, transactions: list) -> dict:
        # Mock analysis
        return {
            "cycles_detected": 1,
            "path": "Company A -> Company B -> Company C -> Company A",
            "circular_trading_risk": "HIGH"
        }
