"""
pipeline_engine.py — Intelli-Credit AI Pipeline (Production v4)
12-Step orchestration engine. Never returns fabricated data.
Progress is broadcast via utils.progress for real-time frontend polling.

Step  1 — PDF page detection (3-bucket: P&L / BS / CF)
Step  2 — Gemini financial extraction (model fallback chain)
Step  3 — Financial data validation (revenue sanity, ratio bounds)
Step  4 — Financial ratio engine (leverage, profitability, coverage, growth)
Step  5 — RAG chunking + context retrieval (legal / industry / management)
Step  6 — FinBERT sentiment analysis
Step  7 — Deep web intelligence (Tavily + DeBERTa)
Step  8 — Corporate graph analysis
Step  9 — Rule-based credit risk scorecard (AAA–D)
Step 10 — Rule-based fraud/anomaly detection
Step 11 — Rule-based risk factor explainability
Step 12 — Gemini CAM generation (9-section bank-grade memo)
"""
import logging
from typing import Dict, Any, Optional, List

from utils.logger import get_logger
from ai_models.document_ai.parser import DocumentParser, FinancialExtractionError
from ai_models.nlp_models.finbert_analysis import FinBERTAnalyzer
from research_agent.research_engine import ResearchEngine
from research_agent.company_graph import CorporateIntelligenceGraph
from risk_models.financial_ratios import FinancialRatioEngine
from risk_models.financial_trends import FinancialTrendAnalyzer
from risk_models.xgboost_model import CreditRiskModel
from risk_models.random_forest_model import FraudDetectionEngine
from explainability.shap_explainer import ModelExplainer
from cam_generator.cam_builder import CAMBuilder
from rag_pipeline.retrieval_engine import RetrievalEngine

from risk_models.affordability_engine import AffordabilityEngine
from structured_data.gst_analyzer import GSTAnalyzer
from structured_data.bank_statement_analyzer import BankStatementAnalyzer
from due_diligence.insights_processor import InsightsProcessor
from external_data.mca_analyzer import MCAAnalyzer
from external_data.litigation_analyzer import LitigationAnalyzer
from corporate_analysis.shareholding_parser import ShareholdingParser
from fraud_detection.circular_trading_detector import CircularTradingDetector
from risk_models.early_warning_signals import EarlyWarningEngine
from risk_models.stress_testing_engine import StressTestingEngine
from corporate_analysis.corporate_network_ai import CorporateNetworkAI
from monitoring.early_warning_monitor import EarlyWarningMonitor
from entity_resolution.entity_resolver import EntityResolver
from risk_models.triangulation_engine import FinancialTriangulationEngine

logger = get_logger(__name__)


class AIPipelineEngine:

    def __init__(self):
        logger.info("Initializing Intelli-Credit AI Pipeline Engine v4...")
        self.doc_parser       = DocumentParser()
        self.finbert          = FinBERTAnalyzer()
        self.research_agent   = ResearchEngine(finbert_analyzer=self.finbert)
        self.corporate_graph  = CorporateIntelligenceGraph()
        self.ratio_engine     = FinancialRatioEngine()
        self.trend_analyzer   = FinancialTrendAnalyzer()
        self.risk_model       = CreditRiskModel()
        self.fraud_engine     = FraudDetectionEngine()
        self.explainer        = ModelExplainer()
        self.cam_builder      = CAMBuilder()
        self.retrieval_engine = RetrievalEngine()
        self.afford_engine    = AffordabilityEngine()

        # Enterprise Modules
        self.gst_analyzer = GSTAnalyzer()
        self.bank_analyzer = BankStatementAnalyzer()
        self.insights_processor = InsightsProcessor()
        self.mca_analyzer = MCAAnalyzer()
        self.litigation_analyzer = LitigationAnalyzer()
        self.shareholding_parser = ShareholdingParser()
        self.circular_detector = CircularTradingDetector()
        self.early_warning = EarlyWarningEngine()
        self.stress_testing = StressTestingEngine()
        self.corporate_network = CorporateNetworkAI()
        self.early_monitor = EarlyWarningMonitor()
        self.entity_resolver = EntityResolver()
        self.triangulation_engine = FinancialTriangulationEngine()

        # Session-level caches — keyed by doc path / company name
        self._doc_cache:      Dict[str, Dict] = {}
        self._research_cache: Dict[str, Dict] = {}

    # ──────────────────────────────────────────────────────────────────────
    def run_pipeline(
        self,
        document_path: str,
        company_name: str,
        request_id: str = "",
        # CAF inputs (optional — passed from /analyze-caf)
        caf_data: Optional[Dict[str, Any]] = None,
        reconciliation: Optional[Dict[str, Any]] = None,
        affordability: Optional[Dict[str, Any]] = None,
        caf_decision: Optional[Dict[str, Any]] = None,
        # Optional structured & due diligence inputs
        field_notes: str = "",
        gst_data: Optional[Dict[str, Any]] = None,
        bank_data: Optional[Dict[str, Any]] = None,
        transactions: Optional[List[Dict[str, Any]]] = None,
    ) -> Dict[str, Any]:
        """
        Execute the full 12-step underwriting pipeline.

        When caf_data / reconciliation / affordability are provided the
        pipeline incorporates those signals into the risk model and final
        credit decision. Otherwise runs in PDF-only mode.
        """
        from utils import progress as prog

        logger.info(f"==> Pipeline START  company={company_name}  doc={document_path}  caf={'yes' if caf_data else 'no'}")

        try:
            # ── STEP 1: PDF Page Detection ─────────────────────────────────────
            prog.update(request_id, 1)
            if document_path not in self._doc_cache:
                logger.info("STEP 1: Detecting financial statement pages...")
                financial_pages = self.doc_parser.detect_financial_pages(document_path)

                # ── STEP 2: Gemini Extraction ──────────────────────────────────
                prog.update(request_id, 2)
                logger.info("STEP 2: Extracting financial data via Gemini (fallback chain)...")
                raw_extracted = self.doc_parser.extract_financial_data(
                    financial_pages, file_path=document_path
                )

                # ── STEP 3: Validation ─────────────────────────────────────────
                prog.update(request_id, 3)
                logger.info("STEP 3: Validating extracted financial data...")
                self.doc_parser.validate_financial_data(raw_extracted)

                self._doc_cache[document_path] = {
                    "financial_data": raw_extracted,
                    "entity_resolution": self.entity_resolver.resolve(document_path, company_name),
                }
                logger.info(f"STEP 3 done: {raw_extracted}")

            financial_data = self._doc_cache[document_path]["financial_data"]
            entity_res = self._doc_cache[document_path].get("entity_resolution") or self.entity_resolver.resolve(document_path, company_name)

            # If running in CAF mode, compute reconciliation & affordability from authoritative Step 3 financials
            if caf_data is not None:
                if reconciliation is None:
                    reconciliation = self.afford_engine.reconcile(caf_data, financial_data)
                if affordability is None:
                    affordability = self.afford_engine.compute_affordability(caf_data, financial_data)
                logger.info(
                    f"[CAF] Pipeline reconciliation: fraud_level={reconciliation['fraud_level']}  "
                    f"dscr={affordability['dscr']:.2f}  ltv={affordability['ltv']:.2f}({affordability['ltv_status']})"
                )

            # ── STEP 4: Financial Ratios ───────────────────────────────────────
            prog.update(request_id, 4)
            logger.info("STEP 4: Computing financial ratios...")
            financial_ratios_pkg = self.ratio_engine.compute_ratios({"financial_data": financial_data})
            ratios = financial_ratios_pkg.get("financial_ratios", {})
            de_val = ratios.get("debt_to_equity")
            pm_val = ratios.get("profit_margin")
            logger.info(
                f"STEP 4 ratios: D/E={f'{de_val:.2f}' if de_val is not None else 'N/A'}  "
                f"PM={f'{pm_val:.2%}' if pm_val is not None else 'N/A'}"
            )

            financial_trends = self.trend_analyzer.analyze_trends(
                document_path, {"financial_data": financial_data}
            )

            # ── STEP 5: RAG Context Retrieval ─────────────────────────────────
            prog.update(request_id, 5)
            logger.info("STEP 5: Chunking + retrieving legal/industry context...")
            chunks = self.doc_parser.extract_document_chunks(document_path, chunk_token_size=1000)
            self.retrieval_engine.ingest_document(document_path, chunks)
            context_queries = [
                "litigation lawsuit regulatory investigation penalty",
                "market outlook sector industry risk competition",
                "management board promoter background key person",
            ]
            retrieved_chunks = self.retrieval_engine.retrieve_multi_chunks(
                document_path, context_queries, top_k=15
            )

            # ── STEP 6: FinBERT Sentiment ──────────────────────────────────────
            prog.update(request_id, 6)
            context_text = " ".join([c.get("chunk_text", "")[:200] for c in retrieved_chunks[:5]])
            if not context_text.strip() and chunks:
                # Fall back to real narrative chunks from the PDF instead of a 4-word placeholder
                narrative = [
                    c.get("chunk_text", "")[:300]
                    for c in chunks
                    if any(k in c.get("chunk_text", "").lower() for k in ("management discussion", "directors", "outlook", "performance", "risk"))
                ]
                context_text = " ".join((narrative or [c.get("chunk_text", "")[:300] for c in chunks])[:4])
            financial_sentiment = (
                self.finbert.analyze_sentiment(context_text)
                if context_text.strip()
                else {"financial_sentiment": {"positive": 0.0, "negative": 0.0, "neutral": 1.0}}
            )

            # ── STEP 7: Deep Web Intelligence ─────────────────────────────────
            prog.update(request_id, 7)
            res_cache_key = f"{company_name}::{entity_res.get('cin') or ''}::{len(entity_res.get('directors') or [])}"
            if res_cache_key not in self._research_cache:
                logger.info("STEP 7: Running Tavily web intelligence & director screening...")
                self._research_cache[res_cache_key] = self.research_agent.investigate_company(
                    company_name,
                    cin=entity_res.get("cin"),
                    location=entity_res.get("registered_office"),
                    directors=entity_res.get("directors"),
                    promoters=entity_res.get("promoters"),
                    subsidiaries=entity_res.get("subsidiaries"),
                )
            else:
                logger.info("STEP 7: Using cached research.")

            external_intell = self._research_cache[res_cache_key].get("external_intelligence", {})

            # ── STEP 8: Corporate Graph ────────────────────────────────────────
            prog.update(request_id, 8)
            network_res = self.corporate_network.analyze_network(company_name, document_path=document_path)
            if entity_res.get("subsidiaries") and (network_res.get("subsidiaries_mentioned") or 0) == 0:
                network_res["subsidiaries_mentioned"] = len(entity_res["subsidiaries"])
            corporate_graph_data = self.corporate_graph.map_company_network(
                company_name,
                external_intelligence=external_intell,
                corporate_network=network_res,
            )

            # ── STEP 9: Credit Risk Scoring ────────────────────────────────────
            prog.update(request_id, 9)
            logger.info("STEP 9: Running credit risk model...")

            # Inject CAF/affordability signals if available
            augmented_ratios = dict(ratios)
            if affordability:
                augmented_ratios["dscr"]           = affordability.get("dscr", 0)
                augmented_ratios["ltv"]            = affordability.get("ltv", 0)
                augmented_ratios["post_loan_de"]   = affordability.get("debt_to_ebitda", 0)
            if reconciliation:
                augmented_ratios["recon_fraud_level"] = reconciliation.get("fraud_level", "LOW")

            risk_prediction = self.risk_model.predict_risk(
                ratios=augmented_ratios,
                trends=financial_trends.get("financial_trends", {}),
                intelligence=external_intell,
                graph=corporate_graph_data.get("corporate_graph", {}),
            )
            logger.info(f"STEP 9: score={risk_prediction['risk_score']}  rating={risk_prediction['credit_rating']}")

            # ── Structured, MCA & Multi-Source Financial Triangulation ─────────
            logger.info("Executing structured analytics, MCA scan & financial triangulation...")
            gst_payload = None
            if gst_data:
                gst_payload = dict(gst_data)
                if not gst_payload.get("financial_revenue"):
                    gst_payload["financial_revenue"] = financial_data.get("revenue", 0)

            gst_res = self.gst_analyzer.analyze(gst_payload)
            bank_res = self.bank_analyzer.analyze(bank_data)
            insight_res = self.insights_processor.process(field_notes)
            circular_res = self.circular_detector.detect(transactions or [])
            mca_res = self.mca_analyzer.analyze(
                company_name,
                cin=entity_res.get("cin"),
                pan=entity_res.get("pan"),
                gstin=entity_res.get("gstin"),
                document_path=document_path,
                entity_resolution=entity_res,
                tavily_client=self.research_agent.tavily_client,
            )
            triangulation_res = self.triangulation_engine.triangulate(
                financial_data=financial_data,
                caf_data=caf_data,
                gst_analysis=gst_res,
                bank_analysis=bank_res,
                mca_filings=mca_res,
                circular_trading=circular_res,
                corporate_network=network_res,
            )

            # Incorporate optional field-note, structured & triangulation risk adjustments cleanly
            adj = int(insight_res.get("insight_risk_adjustment") or 0)
            if gst_res.get("available") and (gst_res.get("variance_pct") or 0) > 15:
                adj += 8
            if bank_res.get("available") and (bank_res.get("cash_flow_risk_score") or 0) > 60:
                adj += 6
            if circular_res.get("available") and circular_res.get("circular_trading_risk") == "HIGH":
                adj += 10
            if mca_res.get("caro_default_reported"):
                adj += 8
            if adj != 0:
                remapped = self.risk_model.assign_rating_and_pd(risk_prediction["risk_score"] + adj)
                risk_prediction.update(remapped)

            # ── STEP 10: Fraud Detection (Multi-Source) ────────────────────────
            prog.update(request_id, 10)
            logger.info("STEP 10: Running multi-source fraud/anomaly detection...")
            fraud_evaluation = self.fraud_engine.evaluate_fraud_risk(
                financial_data=financial_data,
                reconciliation=reconciliation,
                triangulation=triangulation_res,
                gst_analysis=gst_res,
                bank_analysis=bank_res,
                circular_trading=circular_res,
                mca_filings=mca_res,
            )

            # ── STEP 11: SHAP Explainability ──────────────────────────────────
            prog.update(request_id, 11)
            logger.info("STEP 11: Generating SHAP explanations...")
            explanations = self.explainer.explain_prediction(
                ratios=augmented_ratios,
                risk_score=risk_prediction.get("risk_score", 0)
            )

            # ── Final credit decision (unified engine-level + CAF) ─────────────
            unified_decision = None
            if affordability and reconciliation:
                unified_decision = self.afford_engine.final_decision(
                    reconciliation=reconciliation,
                    affordability=affordability,
                    existing_risk_score=risk_prediction["risk_score"],
                    existing_fraud_risk=fraud_evaluation["fraud_risk"],
                )
                engine_decision = {
                    "code": "CONDITIONAL_APPROVAL" if unified_decision["credit_decision"] == "CONDITIONAL APPROVAL" else unified_decision["credit_decision"],
                    "label": f"{unified_decision['credit_decision']} — {unified_decision['decision_rationale']}",
                }
            else:
                engine_decision = self._make_decision(
                    risk_score=risk_prediction["risk_score"],
                    fraud_evaluation=fraud_evaluation,
                    affordability=affordability,
                    reconciliation=reconciliation,
                )

            litigation_res = self.litigation_analyzer.analyze(
                company_name,
                directors=entity_res.get("directors"),
                external_intelligence=external_intell,
                retrieved_chunks=retrieved_chunks,
                pdf_disclosures=mca_res.get("pdf_disclosures"),
            )
            shareholding_res = self.shareholding_parser.parse(document_path)
            warning_res = self.early_warning.detect_signals(
                financial_data,
                {
                    "ratios": ratios,
                    "reconciliation": reconciliation,
                    "external_intelligence": external_intell,
                    "shareholding": shareholding_res,
                    "trends": financial_trends.get("financial_trends", {}),
                },
            )
            for gflag in mca_res.get("governance_flags") or []:
                if gflag not in warning_res:
                    warning_res.append(gflag)
            for dc in litigation_res.get("director_cases") or []:
                d_msg = f"Director screening alert ({dc.get('director_name')}): {dc.get('title') or dc.get('forum')}"
                if d_msg not in warning_res:
                    warning_res.append(d_msg)
            for tflag in triangulation_res.get("flags") or []:
                if tflag not in warning_res:
                    warning_res.append(tflag)
            stress_res = self.stress_testing.simulate(financial_data, affordability=affordability)
            monitor_res = self.early_monitor.monitor(
                company_name,
                risk_score=risk_prediction["risk_score"],
                fraud_risk=fraud_evaluation["fraud_risk"],
                early_warning_signals=warning_res,
                litigation_cases=external_intell.get("litigation_cases", 0),
            )

            # ── STEP 12: CAM Generation ────────────────────────────────────────
            prog.update(request_id, 12)
            logger.info("STEP 12: Generating Credit Appraisal Memo...")
            try:
                cam_output = self.cam_builder.generate_cam(
                    company_name=company_name,
                    financial_data={"financial_data": financial_data},
                    financial_ratios=financial_ratios_pkg,
                    financial_trends=financial_trends,
                    external_intelligence=external_intell,
                    corporate_graph=corporate_graph_data,
                    risk_prediction=risk_prediction,
                    fraud_risk=fraud_evaluation,
                    explanation=explanations,
                    loan_recommendation=engine_decision["label"],
                    entity_resolution=entity_res,
                    mca_filings=mca_res,
                    litigation_intelligence=litigation_res,
                    triangulation=triangulation_res,
                )
            except Exception as cam_err:
                logger.warning(f"CAM failed ({cam_err}) — using local fallback.")
                cam_output = {"cam_report": "CAM generation failed. Please retry."}

            # ── Assemble Response ──────────────────────────────────────────────
            research_available = bool(external_intell.get("research_available", False))
            legal_risk_score = external_intell.get("aggregate_legal_risk_score") if research_available else None

            result = {
                # Entity Resolution
                "entity_resolution": entity_res,
                "company_profile": {
                    "company_name": entity_res.get("legal_name") or company_name,
                    "cin": entity_res.get("cin"),
                    "pan": entity_res.get("pan"),
                    "gstin": entity_res.get("gstin"),
                    "industry": entity_res.get("industry") or "Unknown",
                    "headquarters": entity_res.get("registered_office") or "Unknown",
                    "year_of_incorporation": entity_res.get("year_of_incorporation"),
                },
                "management": entity_res.get("directors") or [],
                # Financial extraction
                "financial_data": financial_data,
                "financial_ratios": ratios,
                # Sentiment + research
                "financial_sentiment": financial_sentiment.get("financial_sentiment", {}),
                "research_results": {
                    "research_available":       research_available,
                    "negative_news":            external_intell.get("negative_news_count", 0),
                    "litigation_cases":         external_intell.get("litigation_cases", 0),
                    "sector_outlook":           external_intell.get("sector_risk", "unknown"),
                    "retrieved_news":           external_intell.get("top_news_sources", []),
                    "news_articles":            external_intell.get("news_articles", []),
                    "tribunal_and_regulatory_hits": external_intell.get("tribunal_and_regulatory_hits", []),
                    "rating_agency_mentions":   external_intell.get("rating_agency_mentions", []),
                    "director_screening":       external_intell.get("director_screening", {}),
                    "aggregate_legal_risk_score": round(float(legal_risk_score), 3) if legal_risk_score is not None else None,
                    "active_litigation_detected": external_intell.get("litigation_cases", 0) > 0,
                },
                "legal_risk_score": round(float(legal_risk_score), 3) if legal_risk_score is not None else 0.0,
                # Risk scoring
                "risk_score":          risk_prediction["risk_score"],
                "default_probability": risk_prediction["default_probability"],
                "credit_rating":       risk_prediction["credit_rating"],
                # Fraud
                "fraud_risk":  fraud_evaluation["fraud_risk"],
                "fraud_flags": fraud_evaluation.get("fraud_flags", []),
                # Explainability
                "top_risk_factors": explanations.get("top_risk_factors", []),
                # Decision + CAM
                "loan_recommendation":   engine_decision["label"],
                "final_credit_decision": engine_decision["code"],
                **({"reconciliation": reconciliation} if reconciliation is not None else {}),
                **({"affordability": affordability} if affordability is not None else {}),
                **({"decision": unified_decision} if unified_decision is not None else {}),
                "cam_report":            cam_output.get("cam_report", ""),
                
                # Enterprise Modules Output
                "gst_analysis": gst_res,
                "bank_statement_analysis": bank_res,
                "due_diligence_insights": insight_res,
                "mca_filings": mca_res,
                "litigation_intelligence": litigation_res,
                "shareholding_pattern": shareholding_res,
                "circular_trading": circular_res,
                "early_warning_signals": warning_res,
                "stress_testing": stress_res,
                "corporate_network": network_res,
                "monitoring_alert": monitor_res,
                "triangulation": triangulation_res,
            }

            prog.complete(request_id)
            logger.info(f"==> Pipeline COMPLETE  company={company_name}  score={result['risk_score']}  decision={result['final_credit_decision']}")
            return result

        except FinancialExtractionError as fee:
            msg = f"Financial extraction failed: {fee.message}"
            logger.error(msg)
            prog.fail(request_id, fee.message)
            return {
                "status": "error",
                "message": "Financial statements could not be extracted reliably.",
                "detail": fee.message,
                "missing_fields": fee.missing_fields,
            }
        except Exception as e:
            logger.error(f"Pipeline execution error: {e}", exc_info=True)
            prog.fail(request_id, str(e))
            return {
                "status": "error",
                "message": "An unexpected error occurred during credit analysis.",
                "detail": str(e),
            }

    # ──────────────────────────────────────────────────────────────────────
    def _make_decision(
        self,
        risk_score: int,
        fraud_evaluation: Dict,
        affordability: Optional[Dict],
        reconciliation: Optional[Dict],
    ) -> Dict[str, str]:
        """
        Produce a final APPROVE / CONDITIONAL_APPROVAL / REJECT decision
        incorporating risk score, fraud flags, DSCR, LTV, and reconciliation.
        Returns {"code": "...", "label": "..."}.
        """
        reject_reasons = []
        conditional_reasons = []

        # Hard rejects
        if risk_score > 70:
            reject_reasons.append(f"Risk score {risk_score}/100 exceeds lending threshold")
        if fraud_evaluation.get("fraud_risk", "low").lower() == "high":
            reject_reasons.append("High fraud risk flags detected in financial statements")
        if reconciliation and reconciliation.get("fraud_level") == "HIGH":
            reject_reasons.append("High-risk data mismatch between CAF and audited financials")

        if affordability:
            dscr = affordability.get("dscr", 0)
            ltv  = affordability.get("ltv", 0)
            de   = affordability.get("debt_to_ebitda", 0)
            if dscr < 1.0:
                reject_reasons.append(f"DSCR={dscr:.2f} < 1.0 — loan unserviceable from EBITDA")
            if ltv > 0.80 and dscr < 1.2:
                reject_reasons.append(f"LTV={ltv:.0%} with low DSCR — dual collateral/serviceability risk")
            if de > 7:
                reject_reasons.append(f"Post-loan Debt/EBITDA={de:.1f}x exceeds 7.0x threshold")

        if not reject_reasons:
            # Conditional
            if risk_score >= 50:
                conditional_reasons.append(f"Risk score {risk_score}/100 — elevated credit risk")
            if fraud_evaluation.get("fraud_risk", "low").lower() == "medium":
                conditional_reasons.append("Medium fraud signal — additional documentation required")
            if reconciliation and reconciliation.get("fraud_level") == "MEDIUM":
                conditional_reasons.append("Minor revenue variance — verification of financials recommended")
            if affordability:
                dscr = affordability.get("dscr", 0)
                ltv  = affordability.get("ltv", 0)
                de   = affordability.get("debt_to_ebitda", 0)
                if 1.0 <= dscr < 1.5:
                    conditional_reasons.append(f"DSCR={dscr:.2f} — moderate debt serviceability")
                if 0.60 <= ltv <= 0.80:
                    conditional_reasons.append(f"LTV={ltv:.0%} — additional collateral recommended")
                if de > 4:
                    conditional_reasons.append(f"Post-loan Debt/EBITDA={de:.1f}x — monitor leverage quarterly")

        if reject_reasons:
            rationale = "; ".join(reject_reasons)
            return {
                "code":  "REJECT",
                "label": f"REJECT — {rationale}",
            }
        elif conditional_reasons:
            rationale = "; ".join(conditional_reasons)
            return {
                "code":  "CONDITIONAL_APPROVAL",
                "label": f"CONDITIONAL APPROVAL — {rationale}",
            }
        else:
            return {
                "code":  "APPROVE",
                "label": "APPROVE — All credit parameters within acceptable thresholds.",
            }
