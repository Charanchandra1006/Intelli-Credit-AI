class StressTestingEngine:
    def simulate(self, financial_data: dict) -> dict:
        # Mock analysis
        return {
            "scenario_revenue_drop_20pct": {"dscr": 0.9, "risk": "HIGH"},
            "scenario_interest_rate_up_200bps": {"dscr": 1.1, "risk": "MODERATE"},
            "scenario_sector_downturn": {"dscr": 1.0, "risk": "HIGH"}
        }
