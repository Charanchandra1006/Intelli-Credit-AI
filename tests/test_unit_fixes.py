import os
import sys
from unittest.mock import patch

import pytest
from fastapi.testclient import TestClient

PROJECT_ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
if PROJECT_ROOT not in sys.path:
    sys.path.insert(0, PROJECT_ROOT)

from ai_models.document_ai.parser import DocumentParser, FinancialExtractionError
from risk_models.affordability_engine import AffordabilityEngine
from risk_models.early_warning_signals import EarlyWarningEngine
from risk_models.stress_testing_engine import StressTestingEngine
from risk_models.financial_trends import FinancialTrendAnalyzer
from research_agent.company_graph import CorporateIntelligenceGraph
from monitoring.early_warning_monitor import EarlyWarningMonitor
from corporate_analysis.shareholding_parser import ShareholdingParser
from external_data.litigation_analyzer import LitigationAnalyzer
from structured_data.gst_analyzer import GSTAnalyzer
from structured_data.bank_statement_analyzer import BankStatementAnalyzer
from fraud_detection.circular_trading_detector import CircularTradingDetector
from external_data.mca_analyzer import MCAAnalyzer
from due_diligence.insights_processor import InsightsProcessor


def test_parser_skips_note_column():
    row = ["Long-term borrowings", "16", "1,38,718.34", "1,10,000.00"]
    assert DocumentParser._extract_current_year_value(row) == pytest.approx(138718.34)
    assert DocumentParser._extract_current_year_value(row, note_col_idx=1) == pytest.approx(138718.34)


def test_parser_unit_multiplier_and_validation():
    assert DocumentParser._detect_unit_multiplier("(Rs. in Lakhs)") == 100_000.0
    assert DocumentParser._detect_unit_multiplier("(₹ in Crores)") == 10_000_000.0

    parser = DocumentParser()
    with pytest.raises(FinancialExtractionError):
        parser.validate_financial_data({"revenue": 0})

    data = {
        "revenue": 721.0,
        "net_profit": 62.0,
        "total_debt": 500.0,
        "equity": 736.0,
        "operating_cash_flow": 100.0,
        "ebitda": 95.0,
        "interest_expense": 12.0,
        "revenue_prior_year": 600.0,
        "net_profit_prior_year": 50.0,
    }
    parser.validate_financial_data(data)
    assert data["revenue"] == pytest.approx(721.0 * 100_000)
    assert data["ebitda"] == pytest.approx(95.0 * 100_000)
    assert data["revenue_prior_year"] == pytest.approx(600.0 * 100_000)


def test_affordability_zero_collateral_and_ebitda_fallback():
    engine = AffordabilityEngine()
    caf = {
        "declared_revenue": 10_000_000,
        "declared_debt": 2_000_000,
        "requested_loan_amount": 5_000_000,
        "tenure_months": 60,
        "interest_rate_percent": 10.0,
        "collateral_value": 0,
    }
    pdf = {
        "revenue": 10_000_000,
        "net_profit": 2_000_000,
        "ebitda": 0,
        "total_debt": 2_000_000,
    }
    afford = engine.compute_affordability(caf, pdf)
    assert afford["ltv"] == 0.0
    assert afford["ltv_status"] == "UNSECURED"
    assert afford["dscr"] > 1.5  # uses 1.3 * net_profit proxy

    recon = engine.reconcile(caf, pdf)
    decision = engine.final_decision(recon, afford, existing_risk_score=35, existing_fraud_risk="low")
    assert decision["credit_decision"] == "CONDITIONAL APPROVAL"
    assert "No collateral provided" in decision["decision_rationale"]


def test_company_graph_no_hardcoded_penalty():
    graph = CorporateIntelligenceGraph().map_company_network("Test Co", external_intelligence={"litigation_cases": 0, "sector_risk": "low"})
    assert graph["corporate_graph"]["director_risk_flags"] == 0


def test_real_analytics_and_unavailable_guards():
    trends = FinancialTrendAnalyzer().analyze_trends(
        "doc.pdf",
        {"revenue": 1200, "net_profit": 150, "revenue_prior_year": 1000, "net_profit_prior_year": 100},
    )["financial_trends"]
    assert trends["revenue_growth"] == pytest.approx(0.2)
    assert trends["net_profit_growth"] == pytest.approx(0.5)
    assert trends["data_availability"] == "multi_year"

    stress = StressTestingEngine().simulate(
        {"ebitda": 20_000_000, "total_debt": 50_000_000, "interest_expense": 5_000_000}
    )
    assert stress["available"] is True
    assert stress["scenario_revenue_drop_20pct"]["dscr"] < stress["scenario_interest_rate_up_200bps"]["dscr"] + 1.0

    ews = EarlyWarningEngine().detect_signals(
        {"revenue": 1000, "net_profit": 100, "operating_cash_flow": -50},
        {"ratios": {"debt_to_equity": 3.2, "interest_coverage": 1.2, "profit_margin": 0.1}},
    )
    assert len(ews) >= 3

    mon = EarlyWarningMonitor().monitor("Test Co", risk_score=30, fraud_risk="low", early_warning_signals=[])
    assert mon["status"] == "NORMAL"
    assert mon["alert"] is None

    assert GSTAnalyzer().analyze(None)["available"] is False
    assert BankStatementAnalyzer().analyze(None)["available"] is False
    assert CircularTradingDetector().detect([])["available"] is False
    assert MCAAnalyzer().analyze("Test Co")["available"] is False
    assert InsightsProcessor().process("")["available"] is False
    assert ShareholdingParser().parse("")["available"] is False
    lit = LitigationAnalyzer().analyze("Test Co", external_intelligence={"litigation_cases": 0, "sector_risk": "low"})
    assert lit["litigation_risk"] == "LOW"


def test_api_analyze_company_returns_422_on_error():
    import main
    client = TestClient(main.app)

    assert client.get("/health").status_code == 200

    with patch("main.run_credit_analysis", return_value={
        "status": "error",
        "message": "Financial statements could not be extracted reliably.",
        "detail": "Revenue missing",
        "missing_fields": ["revenue"],
    }):
        resp = client.post(
            "/analyze-company",
            data={"company_name": "Bad Co", "request_id": "12345678"},
            files={"file": ("report.pdf", b"%PDF-1.4 fake", "application/pdf")},
        )
    assert resp.status_code == 422
    body = resp.json()
    assert body["detail"]["missing_fields"] == ["revenue"]


def test_structured_inputs_and_insights_processor():
    from utils.structured_inputs import parse_gst_bytes, parse_bank_bytes

    gst_csv = b"month,taxable_value,from,to\nApr,5000000,CompA,CompB\nMay,5000000,CompB,CompA\n"
    gst_summary, gst_txs = parse_gst_bytes(gst_csv, "gst.csv")
    assert gst_summary["gst_turnover"] == pytest.approx(10_000_000)
    assert len(gst_txs) == 2

    bank_csv = b"date,description,debit\n2025-01-01,Cheque bounce NSF,100000\n2025-01-02,Cash ATM withdrawal,600000\n2025-01-03,Related party transfer,200000\n"
    bank_summary, _ = parse_bank_bytes(bank_csv, "bank.csv")
    assert bank_summary["cheque_bounces"] == 1
    assert bank_summary["unusual_withdrawals"] == 1
    assert bank_summary["related_party_transfers"] == 1

    neg = InsightsProcessor().process("Factory capacity only 30%, machinery idle")
    assert neg["available"] is True and neg["insight_risk_adjustment"] == 8
    pos = InsightsProcessor().process("Plant at full capacity with strong order book")
    assert pos["available"] is True and pos["insight_risk_adjustment"] == -4

