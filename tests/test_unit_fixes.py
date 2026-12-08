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


def test_phase3_mca_cin_decoding_and_kinara_pdf_disclosures():
    from external_data.mca_analyzer import MCAAnalyzer, decode_cin, _has_affirmative_issue

    decoded = decode_cin("U74899KA1996PTC068587")
    assert decoded is not None
    assert decoded["listing_status"] == "Unlisted"
    assert decoded["roc_state"] == "Karnataka"
    assert decoded["incorporation_year"] == 1996
    assert decoded["company_category"] == "Private Limited Company"
    assert decoded["nic_code"] == "74899"

    assert _has_affirmative_issue(
        "we state that no material uncertainty exists related to going concern.",
        [r"material uncertainty\s+(?:exists\s+)?(?:related\s+to\s+)?going concern"],
        [r"\bno\s+material\s+uncertainty\b"],
    ) is False
    assert _has_affirmative_issue(
        "a material uncertainty exists related to going concern of the company.",
        [r"material uncertainty\s+(?:exists\s+)?(?:related\s+to\s+)?going concern"],
        [r"\bno\s+material\s+uncertainty\b"],
    ) is True

    kinara_pdf = os.path.join(PROJECT_ROOT, "sample_docs", "fy24-annual-report-kinara-capital.pdf")
    mca = MCAAnalyzer().analyze("Kinara Capital", cin="U74899KA1996PTC068587", document_path=kinara_pdf)
    assert mca["available"] is True
    assert mca["cin_decoded"]["incorporation_year"] == 1996
    assert mca["going_concern_uncertainty"] is False
    assert mca["caro_default_reported"] is False


def test_phase3_director_screening_litigation_and_person_persistence(tmp_path, monkeypatch):
    from sqlalchemy import create_engine
    from sqlalchemy.orm import sessionmaker
    import db.database as db_mod
    import db.repository as repo_mod
    from db.models import Finding, Person
    from research_agent.research_engine import ResearchEngine
    from external_data.litigation_analyzer import LitigationAnalyzer

    class _FakeTavily:
        def search(self, query, search_depth="basic", max_results=3):
            if "NCLT OR DRT" in query:
                return {"results": [{
                    "title": "NCLT Mumbai admits petition against Acme Infra",
                    "url": "https://ecourts.example/nclt-acme",
                    "published_date": "2026-02-01",
                    "content": "NCLT initiated insolvency hearing involving Acme Infra CIN L45200MH2010PLC123456.",
                }]}
            if "Rajesh Sharma" in query:
                return {"results": [
                    {
                        "title": "SEBI order against Rajesh Sharma (DIN 01234567)",
                        "url": "https://sebi.example/order-01234567",
                        "published_date": "2026-01-15",
                        "content": "SEBI barred Rajesh Sharma holding DIN 01234567 of Acme Infra for disclosure lapse.",
                    },
                    {
                        "title": "Rajesh Sharma wins local bakery award",
                        "url": "https://news.example/unrelated",
                        "published_date": "2026-01-10",
                        "content": "Rajesh Sharma of Unrelated Bakery opened a new outlet.",
                    },
                ]}
            return {"results": []}

    re_engine = ResearchEngine.__new__(ResearchEngine)
    re_engine.tavily_client = _FakeTavily()
    re_engine.deberta_classifier = None
    re_engine.finbert_analyzer = None

    intel = re_engine.investigate_company(
        "Acme Infra Ltd",
        cin="L45200MH2010PLC123456",
        directors=[{"name": "Rajesh Sharma", "din": "01234567", "designation": "Managing Director"}],
    )["external_intelligence"]

    assert intel["research_available"] is True
    assert len(intel["news_articles"]) == 2  # Unrelated Rajesh Sharma collision filtered out
    assert intel["director_screening"]["flagged_directors"] == ["Rajesh Sharma"]
    assert intel["tribunal_and_regulatory_hits"][0]["forum"] == "NCLT"

    lit = LitigationAnalyzer().analyze(
        "Acme Infra Ltd",
        directors=[{"name": "Rajesh Sharma", "din": "01234567"}],
        external_intelligence=intel,
        retrieved_chunks=[{"chunk_text": "Note 24: Pending arbitration proceedings before tribunal.", "page_number": 42}],
    )
    assert lit["litigation_risk"] == "HIGH"
    assert len(lit["company_cases"]) == 1
    assert len(lit["director_cases"]) == 1
    assert lit["pdf_disclosures"] == 1

    # Verify person-linked finding persistence in DB
    test_db = tmp_path / "test_phase3.db"
    test_engine = create_engine(f"sqlite:///{test_db}", connect_args={"check_same_thread": False})
    TestSession = sessionmaker(autocommit=False, autoflush=False, bind=test_engine)
    monkeypatch.setattr(db_mod, "engine", test_engine)
    monkeypatch.setattr(db_mod, "SessionLocal", TestSession)
    monkeypatch.setattr(repo_mod, "UPLOAD_STORE_DIR", str(tmp_path / "uploads"))
    db_mod.init_db()

    pdf_file = tmp_path / "sample.pdf"
    pdf_file.write_bytes(b"%PDF-1.4 sample")

    saved = repo_mod.persist_analysis_run(
        request_id="phase3person01",
        company_name="Acme Infra Ltd",
        mode="pdf",
        pdf_path=str(pdf_file),
        pdf_filename="sample.pdf",
        result={
            "entity_resolution": {
                "cin": "L45200MH2010PLC123456",
                "directors": [{"name": "Rajesh Sharma", "din": "01234567", "designation": "Managing Director"}],
            },
            "financial_data": {"revenue": 1000},
            "research_results": {
                "research_available": True,
                "negative_news": 1,
                "news_articles": intel["news_articles"],
            },
            "risk_score": 65,
            "credit_rating": "BB",
            "default_probability": 0.15,
            "fraud_risk": "low",
            "final_credit_decision": "CONDITIONAL_APPROVAL",
        },
    )
    assert saved["application_id"] >= 1
    with db_mod.get_db() as db:
        person = db.query(Person).filter(Person.din == "01234567").first()
        assert person is not None
        p_finding = db.query(Finding).filter(Finding.entity_type == "person", Finding.entity_id == person.id).first()
        assert p_finding is not None
        assert p_finding.category == "director_adverse"


def test_phase4_triangulation_circular_paths_and_fraud_rules():
    from utils.structured_inputs import parse_bank_bytes
    from structured_data.gst_analyzer import GSTAnalyzer
    from structured_data.bank_statement_analyzer import BankStatementAnalyzer
    from fraud_detection.circular_trading_detector import CircularTradingDetector
    from risk_models.triangulation_engine import FinancialTriangulationEngine
    from risk_models.random_forest_model import FraudDetectionEngine

    # 1. Bank parser extracts total_credits and total_debits
    bank_csv = (
        b"date,description,debit,credit\n"
        b"2026-01-01,Customer receipt,0,3000000\n"
        b"2026-01-05,Cheque bounce NSF,100000,0\n"
        b"2026-01-10,Cheque return inward,100000,0\n"
    )
    bank_summary, _ = parse_bank_bytes(bank_csv, "bank.csv")
    assert bank_summary["total_credits"] == pytest.approx(3_000_000)
    assert bank_summary["cheque_bounces"] == 2
    bank_res = BankStatementAnalyzer().analyze(bank_summary)
    assert bank_res["total_credits"] == pytest.approx(3_000_000)

    # 2. Circular trading detector captures exact cycle paths and volume
    txs = [
        {"from": "CoA", "to": "CoB", "amount": 500_000},
        {"from": "CoB", "to": "CoC", "amount": 500_000},
        {"from": "CoC", "to": "CoA", "amount": 500_000},
    ]
    circ = CircularTradingDetector().detect(txs)
    assert circ["available"] is True
    assert circ["cycles_detected"] == 1
    assert "CoA" in circ["path"] and "->" in circ["path"]
    assert circ["cycle_volume"] == pytest.approx(1_500_000)
    assert circ["circular_trading_risk"] == "HIGH"

    # 3. Triangulation flags GST divergence, low bank realization, and circular flow
    fin_data = {
        "revenue": 10_000_000,
        "net_profit": 1_200_000,
        "operating_cash_flow": -800_000,
        "total_debt": 4_000_000,
        "interest_expense": 400_000,
        "total_assets": 20_000_000,
        "total_liabilities": 12_000_000,
        "equity": 8_000_000,
        "revenue_prior_year": 3_000_000,
    }
    gst_res = GSTAnalyzer().analyze({"gst_turnover": 6_000_000, "financial_revenue": 10_000_000})
    tri = FinancialTriangulationEngine().triangulate(
        financial_data=fin_data,
        gst_analysis=gst_res,
        bank_analysis=bank_res,
        circular_trading=circ,
    )
    assert tri["available"] is True
    assert tri["overall_integrity"] == "MISMATCH"
    assert tri["triangulation_score"] < 50
    assert "GST Returns" in tri["sources_compared"]
    assert "Bank Statements" in tri["sources_compared"]

    # 4. FraudDetectionEngine catches multi-source triangulation, circular, bank & YoY spike rules
    fraud = FraudDetectionEngine().evaluate_fraud_risk(
        financial_data=fin_data,
        triangulation=tri,
        gst_analysis=gst_res,
        bank_analysis=bank_res,
        circular_trading=circ,
    )
    assert fraud["fraud_risk"] == "high"
    joined = " | ".join(fraud["fraud_flags"])
    assert "TRIANGULATION_GST_MISMATCH" in joined
    assert "CIRCULAR_TRADING" in joined
    assert "BANK_DISTRESS" in joined
    assert "REVENUE_QUALITY_SPIKE" in joined


def test_phase5_repayment_behaviour_and_review_flow():
    from utils.structured_inputs import parse_bank_bytes
    from structured_data.bank_statement_analyzer import BankStatementAnalyzer

    clean_csv = (
        b"date,description,debit,credit\n"
        b"2026-01-01,Customer receipts,0,1200000\n"
        b"2026-01-05,Term Loan EMI Paid,150000,0\n"
        b"2026-02-05,NACH Loan Repayment,150000,0\n"
    )
    clean_sum, _ = parse_bank_bytes(clean_csv, "clean.csv")
    clean_res = BankStatementAnalyzer().analyze(clean_sum)
    assert clean_res["emi_payments"] == 2
    assert clean_res["emi_bounces"] == 0
    assert clean_res["emi_outflow_total"] == pytest.approx(300_000)
    assert clean_res["net_cash_flow_ratio"] == pytest.approx(4.0)
    assert clean_res["repayment_discipline"] == "REGULAR"

    stressed_csv = (
        b"date,description,debit,credit\n"
        b"2026-01-01,Sales deposit,0,400000\n"
        b"2026-01-05,NACH EMI Return Insufficient Funds,0,0\n"
        b"2026-01-08,Cheque bounce NSF,50000,0\n"
    )
    stressed_sum, _ = parse_bank_bytes(stressed_csv, "stressed.csv")
    stressed_res = BankStatementAnalyzer().analyze(stressed_sum)
    assert stressed_res["emi_bounces"] == 1
    assert stressed_res["cheque_bounces"] == 2
    assert stressed_res["repayment_discipline"] == "STRESSED"


def test_e2e_regressions_indas_liabilities_and_director_profile_guard():
    from research_agent.research_engine import ResearchEngine

    # 1. Ind-AS Schedule III: non-current liabilities mistakenly put in total_liabilities
    parser = DocumentParser()
    indas_data = {
        "revenue": 494_900_000,
        "total_assets": 4_932_800_000,
        "equity": 4_178_800_000,
        "total_liabilities": 75_400_000,
        "current_liabilities": 587_700_000,
        "total_debt": 0,
    }
    parser.validate_financial_data(indas_data)
    assert indas_data["total_liabilities"] == pytest.approx(663_100_000)

    # 1b. Sanity check flags 10x decimal errors on total_debt > total_assets/total_liabilities
    assert DocumentParser._check_extraction_sanity({
        "revenue": 7_210_674_000,
        "total_assets": 30_513_964_000,
        "total_liabilities": 23_149_591_000,
        "total_debt": 221_683_400_000,
        "equity": 7_364_373_000,
    }) != ""

    # 2. Neutral executive compensation bio does NOT trigger flagged_directors
    class _FakeFinbert:
        def analyze_sentiment(self, _text):
            return {"financial_sentiment": {"negative": 0.65, "positive": 0.1, "neutral": 0.25}}

    class _FakeTavilyProfile:
        def search(self, query, search_depth="basic", max_results=3):
            if "Vipin" in query:
                return {"results": [{
                    "title": "Reliance Industrial Infrastructure Company Profile",
                    "url": "https://finance.yahoo.com/quote/RIIL.NS/profile",
                    "content": "Mr. Vipin Chandra Sati Whole-time Director total pay 9,800,000 Reliance Industrial Infrastructure.",
                }]}
            return {"results": []}

    re_engine = ResearchEngine.__new__(ResearchEngine)
    re_engine.tavily_client = _FakeTavilyProfile()
    re_engine.deberta_classifier = None
    re_engine.finbert_analyzer = _FakeFinbert()

    intel = re_engine.investigate_company(
        "Reliance Industrial Infrastructure Limited",
        directors=[{"name": "Vipin Chandra Sati", "designation": "Executive Director"}],
    )["external_intelligence"]
    assert intel["director_screening"]["flagged_directors"] == []
    assert intel["director_screening"]["clean_directors"] == ["Vipin Chandra Sati"]








