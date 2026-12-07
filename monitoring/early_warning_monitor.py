"""Real-time monitoring alert synthesizer derived from computed risk and warning signals."""
from typing import Dict, Any, List


class EarlyWarningMonitor:
    def monitor(
        self,
        company_name: str,
        risk_score: int = 0,
        fraud_risk: str = "low",
        early_warning_signals: List[str] = None,
        litigation_cases: int = 0,
    ) -> Dict[str, Any]:
        """Generate monitoring alert status from actual pipeline risk outputs."""
        signals = early_warning_signals or []
        fraud = (fraud_risk or "low").lower()

        if risk_score > 70 or fraud == "high" or len(signals) >= 3:
            return {
                "status": "ALERT",
                "alert": "HIGH-PRIORITY RISK WATCH",
                "message": (
                    f"{company_name} triggered {len(signals)} early warning signal(s) "
                    f"(risk score {risk_score}/100, fraud risk {fraud.upper()}, "
                    f"litigation mentions {litigation_cases})."
                ),
            }

        if risk_score >= 50 or fraud == "medium" or signals:
            return {
                "status": "WATCH",
                "alert": "ENHANCED MONITORING RECOMMENDED",
                "message": (
                    f"{company_name} has {len(signals)} advisory signal(s) "
                    f"at risk score {risk_score}/100. Schedule quarterly covenant review."
                ),
            }

        return {
            "status": "NORMAL",
            "alert": None,
            "message": f"No active early-warning alerts for {company_name} (risk score {risk_score}/100).",
        }
