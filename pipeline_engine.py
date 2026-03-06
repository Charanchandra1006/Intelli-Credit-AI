from typing import Dict, Any, List
from utils.logger import get_logger
from utils.validators import validate_pipeline_output

# Import AI Modules
from ai_models.document_ai.parser import DocumentParser
from ai_models.nlp_models.finbert_analysis import FinBERTAnalyzer
from research_agent.research_engine import ResearchEngine
from risk_models.financial_features import FinancialFeatureEngineer
from risk_models.xgboost_model import CreditRiskModel
from risk_models.random_forest_model import FraudDetectionEngine
from explainability.shap_explainer import ModelExplainer
from cam_generator.cam_builder import CAMBuilder
from rag_pipeline.retrieval_engine import RetrievalEngine

logger = get_logger(__name__)

class AIPipelineEngine:
    def __init__(self):
        logger.info("Initializing AI Pipeline Engine...")
        self.doc_parser = DocumentParser()
        self.finbert_analyzer = FinBERTAnalyzer() # Phase 1
        self.research_agent = ResearchEngine() # Includes DeBERTa inside (Phase 2)
        self.feature_engineer = FinancialFeatureEngineer()
        self.risk_model = CreditRiskModel()
        self.fraud_engine = FraudDetectionEngine()
        self.explainer = ModelExplainer()
        self.cam_builder = CAMBuilder()
        self.retrieval_engine = RetrievalEngine()
        
        # Performance Optimization: Caches
        self._research_cache: Dict[str, Dict[str, Any]] = {}
        self._document_cache: Dict[str, Dict[str, Any]] = {}

    def run_pipeline(self, document_path: str, company_name: str) -> Dict[str, Any]:
        """
        Orchestrates the entire AI credit decisioning workflow end-to-end.
        """
        logger.info(f"==> Starting credit analysis for company: {company_name}")
        logger.info(f"Target Document: {document_path}")
        
        try:
            # 1. Document Parsing
            if document_path in self._document_cache:
                logger.info(f"[Optimization] Using cached document data for {document_path}")
                financial_data = self._document_cache[document_path]
            else:
                logger.info("Executing Document Intelligence...")
                financial_data = self.doc_parser.parse_pdf(document_path)
                self._document_cache[document_path] = financial_data
                
            # 2. Phase 1: FinBERT Sentiment Analysis
            logger.info("Executing FinBERT Sentiment Analysis...")
            # Simulated text extracted from the report
            extracted_text = "The overall company health looks solid. However, debt ratios and revenue decline pose slight challenges moving forward in Q4."
            financial_sentiment = self.finbert_analyzer.analyze_sentiment(extracted_text)
                
            # 3. Phase 2: Research Agent and DeBERTa execution
            if company_name in self._research_cache:
                logger.info(f"[Optimization] Using cached research data for {company_name}")
                research_data = self._research_cache[company_name]
            else:
                logger.info("Executing Research Agent (including DeBERTa Classification)...")
                research_data = self.research_agent.investigate_company(company_name)
                self._research_cache[company_name] = research_data
                
            # RAG Optimization: Generate Embeddings using BGE
            text_chunks = [f"{company_name} financial background check {i}" for i in range(3)]
            logger.info("Batch generating text embeddings via BAAI/bge-large-en...")
            self.retrieval_engine.embedder.generate_embeddings(text_chunks)

            # 4. Financial features
            logger.info("Executing Financial Feature Engineering...")
            financial_features = self.feature_engineer.compute_features(financial_data)
            
            # 5. Credit risk prediction
            logger.info("Executing Credit Risk Prediction Model (XGBoost)...")
            risk_prediction = self.risk_model.predict_risk(financial_features, research_data)
            
            # 6. Fraud detection
            logger.info("Executing Fraud Detection Engine...")
            fraud_evaluation = self.fraud_engine.evaluate_fraud_risk(financial_features)
            
            # 7. Explainability
            logger.info("Executing Explainable AI...")
            explanations = self.explainer.explain_prediction(financial_features)
            
            # Generate loan recommendation
            loan_recommendation = self._extract_recommendation(risk_prediction.get("risk_score", 0))
            
            # 8. Phase 5 & 6: CAM Generation (Gemini)
            logger.info("Executing CAM Report Generator (Gemini 1.5 Pro)...")
            cam_output = self.cam_builder.generate_cam(
                financial_data=financial_data,
                financial_sentiment=financial_sentiment.get("financial_sentiment", {}),
                research_data=research_data,
                risk_prediction=risk_prediction,
                fraud_risk=fraud_evaluation,
                explanation=explanations,
                loan_recommendation=loan_recommendation
            )
            
            # Final output mapping ensuring the latest Phase 6 schema matches
            result = {
                "financial_data": financial_data,
                "financial_sentiment": financial_sentiment.get("financial_sentiment", {}),
                "research_results": research_data,
                "legal_risk_score": research_data.get("aggregate_legal_risk_score", 0.0),
                "risk_score": float(risk_prediction.get("risk_score", 0.0)),
                "default_probability": float(risk_prediction.get("default_probability", 0.0)),
                "fraud_risk": fraud_evaluation.get("fraud_risk", "Unknown"),
                "top_risk_factors": explanations.get("top_risk_factors", []),
                "cam_report": cam_output.get("cam_report", "")
            }
            
            logger.info("Validating standardized output schema...")
            validate_pipeline_output(result)
            
            logger.info(f"==> Successfully completed analysis for {company_name}")
            return result
            
        except Exception as e:
            logger.error(f"Error during pipeline execution for {company_name}: {str(e)}", exc_info=True)
            return {
                "error": str(e),
                "status": "failed"
            }

    def _extract_recommendation(self, risk_score: int) -> str:
        if risk_score > 80:
            return "REJECT"
        elif risk_score > 60:
            return "PROCEED WITH CAUTION"
        else:
            return "APPROVE"
