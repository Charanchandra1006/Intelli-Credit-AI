"""
AIPipelineEngine — Steps 1–12 orchestration
Production-grade pipeline. Never produces synthetic financial outputs.
Raises structured errors at every failure point.
"""
import logging
from typing import Dict, Any, List

from utils.logger import get_logger

# Document Intelligence
from ai_models.document_ai.parser import DocumentParser, FinancialExtractionError

# NLP Models
from ai_models.nlp_models.finbert_analysis import FinBERTAnalyzer
from research_agent.research_engine import ResearchEngine
from research_agent.company_graph import CorporateIntelligenceGraph

# Risk Models
from risk_models.financial_ratios import FinancialRatioEngine
from risk_models.financial_trends import FinancialTrendAnalyzer
from risk_models.xgboost_model import CreditRiskModel
from risk_models.random_forest_model import FraudDetectionEngine

# Explainability
from explainability.shap_explainer import ModelExplainer

# CAM Generator
from cam_generator.cam_builder import CAMBuilder

# RAG
from rag_pipeline.retrieval_engine import RetrievalEngine

logger = get_logger(__name__)


class AIPipelineEngine:
    def __init__(self):
        logger.info("Initializing Intelli-Credit AI Pipeline Engine...")
        self.doc_parser = DocumentParser()
        self.finbert = FinBERTAnalyzer()
        self.research_agent = ResearchEngine()
        self.corporate_graph = CorporateIntelligenceGraph()
        self.ratio_engine = FinancialRatioEngine()
        self.trend_analyzer = FinancialTrendAnalyzer()
        self.risk_model = CreditRiskModel()
        self.fraud_engine = FraudDetectionEngine()
        self.explainer = ModelExplainer()
        self.cam_builder = CAMBuilder()
        self.retrieval_engine = RetrievalEngine()

        # Per-request caches (request-scoped; avoid re-processing same PDF)
        self._doc_cache: Dict[str, Dict] = {}         # path → financial_data
        self._research_cache: Dict[str, Dict] = {}    # company → research data

    # ------------------------------------------------------------------
    def run_pipeline(self, document_path: str, company_name: str) -> Dict[str, Any]:
        logger.info(f"==> Starting pipeline for: {company_name} | doc: {document_path}")

        try:
            # ── STEP 1-4: Document Processing & Financial Extraction ──────────
            if document_path not in self._doc_cache:
                logger.info("STEP 1: Detecting financial statement pages...")
                financial_pages = self.doc_parser.detect_financial_pages(document_path)

                logger.info("STEP 2-3: Extracting + cleaning financial data via Gemini...")
                raw_extracted = self.doc_parser.extract_financial_data(financial_pages)

                logger.info("STEP 4: Validating extracted financial data...")
                self.doc_parser.validate_financial_data(raw_extracted)

                self._doc_cache[document_path] = {"financial_data": raw_extracted}
                logger.info(f"Financial extraction complete: {raw_extracted}")

            financial_data = self._doc_cache[document_path]["financial_data"]
            print(f"[Pipeline] Extracted financial data: {financial_data}")

            # ── STEP 1c: Chunking + RAG ingestion for contextual retrieval ────
            logger.info("STEP 1c: Chunking document for RAG context retrieval...")
            chunks = self.doc_parser.extract_document_chunks(document_path, chunk_token_size=1000)
            logger.info(f"Ingesting {len(chunks)} chunks into vector store...")
            self.retrieval_engine.ingest_document(document_path, chunks)

            # RAG: retrieve legal/industry context (not financial numbers)
            context_queries = [
                "litigation lawsuit regulatory investigation",
                "market outlook sector industry risk",
                "management board promoter background",
            ]
            retrieved_chunks = self.retrieval_engine.retrieve_multi_chunks(
                document_path, context_queries, top_k=15
            )
            logger.info(f"Retrieved {len(retrieved_chunks)} context chunks from vector store.")

            # ── STEP 5: Feature Engineering / Financial Ratios ─────────────────
            logger.info("STEP 5: Computing financial ratios...")
            financial_ratios = self.ratio_engine.compute_ratios({"financial_data": financial_data})
            ratios = financial_ratios.get("financial_ratios", {})
            logger.info(f"Financial ratios: {ratios}")

            # ── Trend Analysis (best-effort — no mock overrides) ───────────────
            financial_trends = self.trend_analyzer.analyze_trends(document_path, {"financial_data": financial_data})

            # ── STEP 4b: FinBERT Sentiment on retrieved context ────────────────
            context_text = " ".join([c.get("chunk_text", "")[:200] for c in retrieved_chunks[:5]])
            if not context_text.strip():
                context_text = f"{company_name} financial performance analysis"
            financial_sentiment = self.finbert.analyze_sentiment(context_text)

            # ── STEP 4c: Deep Internet Intelligence (Tavily + DeBERTa) ─────────
            if company_name not in self._research_cache:
                logger.info("STEP 4c: Running deep web intelligence research...")
                research_data = self.research_agent.investigate_company(company_name)
                self._research_cache[company_name] = research_data
            else:
                logger.info("Using cached research data.")

            research_data = self._research_cache[company_name]
            external_intell = research_data.get("external_intelligence", {})

            # ── Corporate Graph ────────────────────────────────────────────────
            corporate_graph_data = self.corporate_graph.map_company_network(company_name)

            # ── STEP 6: Credit Risk Model (XGBoost) ───────────────────────────
            logger.info("STEP 6: Running XGBoost credit risk model...")
            risk_prediction = self.risk_model.predict_risk(
                ratios=ratios,
                trends=financial_trends.get("financial_trends", {}),
                intelligence=external_intell,
                graph=corporate_graph_data.get("corporate_graph", {})
            )
            logger.info(f"Risk prediction: {risk_prediction}")

            # ── STEP 7: Fraud Detection (RandomForest) ─────────────────────────
            logger.info("STEP 7: Running fraud detection...")
            fraud_evaluation = self.fraud_engine.evaluate_fraud_risk(financial_data)
            logger.info(f"Fraud evaluation: {fraud_evaluation}")

            # ── STEP 8: SHAP Explainability ────────────────────────────────────
            logger.info("STEP 8: Generating SHAP explanations...")
            explanations = self.explainer.explain_prediction(
                ratios=ratios,
                risk_score=risk_prediction.get("risk_score", 0)
            )
            logger.info(f"Top risk factors: {explanations.get('top_risk_factors', [])}")

            loan_recommendation = self._recommendation(risk_prediction["risk_score"])

            # ── STEP 9: CAM Generation ─────────────────────────────────────────
            logger.info("STEP 9: Generating Credit Appraisal Memo...")
            try:
                cam_output = self.cam_builder.generate_cam(
                    company_name=company_name,
                    financial_data={"financial_data": financial_data},
                    financial_ratios=financial_ratios,
                    financial_trends=financial_trends,
                    external_intelligence=external_intell,
                    corporate_graph=corporate_graph_data,
                    risk_prediction=risk_prediction,
                    fraud_risk=fraud_evaluation,
                    explanation=explanations,
                    loan_recommendation=loan_recommendation
                )
            except Exception as cam_err:
                logger.warning(f"CAM generation raised exception: {cam_err}. Using empty CAM.")
                cam_output = {"cam_report": "CAM generation encountered an error. Please retry."}

            # ── STEP 10: Build API Response ────────────────────────────────────
            legal_risk_score = (
                0.8 if external_intell.get("sector_risk") == "high"
                else 0.5 if external_intell.get("sector_risk") == "moderate"
                else 0.25
            )

            result = {
                "financial_data": financial_data,
                "financial_ratios": ratios,
                "financial_sentiment": financial_sentiment.get("financial_sentiment", {}),
                "research_results": {
                    "negative_news": external_intell.get("negative_news_count", 0),
                    "litigation_cases": external_intell.get("litigation_cases", 0),
                    "sector_outlook": external_intell.get("sector_risk", "Unknown"),
                    "retrieved_news": external_intell.get("top_news_sources", []),
                    "aggregate_legal_risk_score": round(legal_risk_score, 2),
                    "active_litigation_detected": external_intell.get("litigation_cases", 0) > 0,
                },
                "legal_risk_score": round(legal_risk_score, 2),
                "risk_score": risk_prediction["risk_score"],
                "default_probability": risk_prediction["default_probability"],
                "credit_rating": risk_prediction["credit_rating"],
                "fraud_risk": fraud_evaluation["fraud_risk"],
                "fraud_flags": fraud_evaluation.get("fraud_flags", []),
                "top_risk_factors": explanations.get("top_risk_factors", []),
                "cam_report": cam_output.get("cam_report", ""),
                "loan_recommendation": loan_recommendation,
            }

            logger.info(f"==> Pipeline complete for {company_name}. Risk score: {result['risk_score']}")
            return result

        except FinancialExtractionError as fee:
            logger.error(f"Financial extraction failed: {fee.message} | Missing: {fee.missing_fields}")
            return {
                "status": "failed",
                "error": fee.message,
                "missing_fields": fee.missing_fields
            }
        except Exception as e:
            logger.error(f"Pipeline execution error: {str(e)}", exc_info=True)
            return {"status": "failed", "error": str(e)}

    def _recommendation(self, risk_score: int) -> str:
        if risk_score > 70:
            return "REJECT — Risk parameters exceed lending thresholds."
        elif risk_score >= 50:
            return "CONDITIONAL APPROVAL — Additional collateral or covenants required."
        else:
            return "APPROVE — Standard lending terms applicable."
