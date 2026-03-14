class EarlyWarningMonitor:
    def monitor(self, company_name: str) -> dict:
        # Mock analysis
        return {
            "alert": "EARLY WARNING ALERT",
            "message": "Risk score increased from 42 -> 63 due to litigation updates and margin compression."
        }
