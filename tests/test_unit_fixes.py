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
    lit_unavail = LitigationAnalyzer().analyze("Test Co", external_intelligence={"research_available": False})
    assert lit_unavail["litigation_risk"] == "UNAVAILABLE"
    lit = LitigationAnalyzer().analyze("Test Co", external_intelligence={"research_available": True, "litigation_cases": 0, "sector_risk": "low"})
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


def test_phase0_hardening_ratios_research_dscr_and_upload_validation():
    import main
    from risk_models.financial_ratios import FinancialRatioEngine
    from risk_models.xgboost_model import CreditRiskModel
    from research_agent.research_engine import ResearchEngine

    # 1. Ratio engine does not fabricate 9% interest or 1.3x EBITDA
    ratios = FinancialRatioEngine().compute_ratios({
        "revenue": 1_000_000,
        "net_profit": 100_000,
        "total_debt": 500_000,
        "equity": 500_000,
        "operating_cash_flow": 120_000,
    })["financial_ratios"]
    assert ratios["interest_coverage"] is None
    assert ratios["ebitda_margin"] is None

    # Derives EBITDA from PBT + Interest + Depreciation when omitted
    ratios2 = FinancialRatioEngine().compute_ratios({
        "revenue": 1_000_000,
        "net_profit": 100_000,
        "pbt": 140_000,
        "interest_expense": 50_000,
        "depreciation": 30_000,
        "total_debt": 500_000,
        "equity": 500_000,
    })["financial_ratios"]
    assert ratios2["ebitda_margin"] == pytest.approx(0.22)
    assert ratios2["interest_coverage"] == pytest.approx(4.4)

    # 2. Sanity check catches EBITDA > 1.5x revenue & BS mismatch
    assert DocumentParser._check_extraction_sanity({"revenue": 100, "ebitda": 200}) != ""
    assert DocumentParser._check_extraction_sanity({
        "revenue": 1000, "ebitda": 200, "total_assets": 1000, "total_liabilities": 200, "equity": 200
    }) != ""
    assert DocumentParser._check_extraction_sanity({
        "revenue": 1000, "ebitda": 200, "total_assets": 1000, "total_liabilities": 600, "equity": 400
    }) == ""

    # 3. DSCR includes existing interest service
    afford = AffordabilityEngine().compute_affordability(
        {"requested_loan_amount": 1_000_000, "tenure_months": 60, "interest_rate_percent": 10.0, "collateral_value": 2_000_000},
        {"ebitda": 1_000_000, "total_debt": 5_000_000, "interest_expense": 500_000},
    )
    assert afford["existing_interest_service"] == pytest.approx(500_000)
    assert afford["dscr"] < 1.5  # ~1.33x including existing interest, not ~3.9x

    # 4. ResearchEngine unavailable never scores placeholders
    re_engine = ResearchEngine.__new__(ResearchEngine)
    re_engine.tavily_client = None
    re_engine.deberta_classifier = None
    re_engine.finbert_analyzer = None
    res = re_engine.investigate_company("Test Co")["external_intelligence"]
    assert res["research_available"] is False
    assert res["top_news_sources"] == []

    # CreditRiskModel ignores unavailable research and remaps rating/PD cleanly
    score_res = CreditRiskModel().predict_risk(ratios, {}, res, {})
    remapped = CreditRiskModel.assign_rating_and_pd(score_res["risk_score"] + 40)
    assert remapped["credit_rating"] != "AAA"

    # 5. Upload validation: rejects non-%PDF magic bytes and sanitizes traversal names
    client = TestClient(main.app)
    bad = client.post(
        "/analyze-company",
        data={"company_name": "Bad PDF", "request_id": "badmagic01"},
        files={"file": ("../../evil.pdf", b"NOT_A_PDF_FILE", "application/pdf")},
    )
    assert bad.status_code == 400
    assert "%PDF" in bad.json()["detail"]


def test_phase1_db_persistence_and_history_endpoints(tmp_path, monkeypatch):
    from sqlalchemy import create_engine
    from sqlalchemy.orm import sessionmaker
    import db.database as db_mod
    import db.repository as repo_mod
    import main

    # Strict NeonDB validation: rejects empty or sqlite URLs, normalizes postgres://
    monkeypatch.setenv("DATABASE_URL", "")
    with pytest.raises(RuntimeError):
        db_mod.get_database_url()
    monkeypatch.setenv("DATABASE_URL", "sqlite:///local.db")
    with pytest.raises(RuntimeError):
        db_mod.get_database_url()
    monkeypatch.setenv("DATABASE_URL", "postgres://user:pass@ep-cool-123.us-east-2.aws.neon.tech/neondb?sslmode=require")
    assert db_mod.get_database_url().startswith("postgresql+psycopg://")

    test_db = tmp_path / "test_phase1.db"
    test_engine = create_engine(f"sqlite:///{test_db}", connect_args={"check_same_thread": False})
    TestSession = sessionmaker(autocommit=False, autoflush=False, bind=test_engine)

    monkeypatch.setattr(db_mod, "engine", test_engine)
    monkeypatch.setattr(db_mod, "SessionLocal", TestSession)
    monkeypatch.setattr(repo_mod, "UPLOAD_STORE_DIR", str(tmp_path / "uploads"))
    db_mod.init_db()

    mock_pipeline_out = {
        "financial_data": {"revenue": 500_000_000, "net_profit": 50_000_000, "total_debt": 100_000_000, "equity": 300_000_000, "revenue_prior_year": 420_000_000},
        "financial_ratios": {"debt_to_equity": 0.33, "profit_margin": 0.10},
        "financial_sentiment": {"positive": 0.7, "negative": 0.1, "neutral": 0.2},
        "research_results": {
            "research_available": True,
            "negative_news": 0,
            "litigation_cases": 0,
            "sector_outlook": "low",
            "retrieved_news": ["Clean article"],
            "news_articles": [{"title": "Clean News", "url": "https://example.com/news", "published_date": "2026-01-01", "snippet": "Company expanded operations."}],
            "aggregate_legal_risk_score": 0.1,
            "active_litigation_detected": False,
        },
        "legal_risk_score": 0.1,
        "risk_score": 28,
        "default_probability": 0.0336,
        "credit_rating": "AA",
        "fraud_risk": "low",
        "fraud_flags": [],
        "top_risk_factors": ["Low Debt-to-Equity ratio"],
        "early_warning_signals": [],
        "loan_recommendation": "APPROVE — All thresholds ok",
        "final_credit_decision": "APPROVE",
        "cam_report": "1. BORROWER OVERVIEW...",
    }

    client = TestClient(main.app)
    with patch("main.run_credit_analysis", return_value=mock_pipeline_out):
        resp = client.post(
            "/analyze-company",
            data={"company_name": "Persist Test Ltd", "request_id": "phase1dbtest01"},
            files={"file": ("annual.pdf", b"%PDF-1.4 sample content", "application/pdf")},
        )
    assert resp.status_code == 200
    body = resp.json()
    app_id = body["application_id"]
    assert app_id >= 1

    apps = client.get("/applications").json()["applications"]
    assert len(apps) == 1
    assert apps[0]["company_name"] == "Persist Test Ltd"
    assert apps[0]["decision"] == "APPROVE"

    detail = client.get(f"/applications/{app_id}").json()
    assert detail["documents"][0]["sha256"]
    assert len(detail["financials"]) == 5
    assert len(detail["findings"]) == 1
    assert detail["findings"][0]["source"]["url"] == "https://example.com/news"

    ov = client.post(
        f"/applications/{app_id}/override",
        json={"reviewer": "A. Sharma", "override_decision": "CONDITIONAL APPROVAL", "override_reason": "Require board resolution"},
    )
    assert ov.status_code == 200
    assert ov.json()["override_decision"] == "CONDITIONAL APPROVAL"
    assert client.get("/applications").json()["applications"][0]["decision"] == "CONDITIONAL APPROVAL"


def test_phase2_entity_resolution_validators_and_kinara_regex():
    from entity_resolution import validate_cin, validate_din, validate_pan, validate_gstin, EntityResolver

    assert validate_cin("U74140KA2011PTC059210") == "U74140KA2011PTC059210"
    assert validate_cin("BAD_CIN") is None
    assert validate_din("03527549") == "03527549"
    assert validate_din("123") is None
    assert validate_pan("AABCK1234F") == "AABCK1234F"
    assert validate_gstin("29AABCK1234F1Z5") == "29AABCK1234F1Z5"
    assert validate_gstin("INVALID") is None

    # Test real regex extraction against Kinara Capital PDF without burning Gemini quota
    resolver = EntityResolver.__new__(EntityResolver)
    resolver.client = None
    kinara_pdf = os.path.join(PROJECT_ROOT, "sample_docs", "fy24-annual-report-kinara-capital.pdf")
    res = resolver.resolve(kinara_pdf, "Kinara Capital")
    assert res["cin"] is not None
    assert validate_cin(res["cin"]) == res["cin"]
    assert res["resolution_confidence"] >= 0.9




