import os
import json
import logging
from typing import Dict, Any

logger = logging.getLogger(__name__)

class CAMBuilder:
    def __init__(self):
        logger.info("Initializing CAM Generation Engine...")
        self.client = None
        try:
            from google import genai
            api_key = os.getenv("GEMINI_API_KEY")
            if api_key:
                # Initialize the standard official client mapping
                self.client = genai.Client(api_key=api_key)
                logger.info("Gemini 1.5 Pro (via google-genai) loaded successfully.")
            else:
                logger.warning("No GEMINI_API_KEY environment variable provided (falling back to mock).")
        except Exception as e:
            logger.warning(f"Failed to load Gemini SDK (falling back to mock): {e}")

    def generate_cam(self, 
                     financial_data: Dict[str, Any], 
                     financial_sentiment: Dict[str, Any],
                     research_data: Dict[str, Any], 
                     risk_prediction: Dict[str, Any],
                     fraud_risk: Dict[str, str],
                     explanation: Dict[str, Any],
                     loan_recommendation: str) -> Dict[str, str]:
        """
        Generate professional Credit Appraisal Memo using Gemini 1.5 Pro.
        """
        logger.info("Generating Credit Appraisal Memo (CAM) via Gemini 1.5 Pro...")
        
        prompt = f"""
        Generate a professional Credit Appraisal Memo (CAM) based on the following analysis:
        
        Company Overview & Sector Context:
        - Research Summary: {json.dumps(research_data)}
        
        Financial Analysis:
        - Extracted Financials: {json.dumps(financial_data)}
        - Financial Text Sentiment (FinBERT): {json.dumps(financial_sentiment)}
        
        Risk Assessment:
        - Default Risk Score: {risk_prediction.get('risk_score')}/100
        - Legal & Litigation Risk (DeBERTa): {research_data.get('aggregate_legal_risk_score')} (Active Litigation: {research_data.get('active_litigation_detected')})
        - Key Risk Factors (SHAP): {', '.join(explanation.get('top_risk_factors', []))}
        
        Fraud Detection:
        - Fraud Risk Level (Random Forest): {fraud_risk.get('fraud_risk')}
        
        Loan Recommendation:
        - Standard Policy Recommendation: {loan_recommendation}
        
        Provide a fully structured professional report including:
        1. Company Overview
        2. Financial Analysis
        3. Risk Assessment
        4. Fraud Detection
        5. Loan Recommendation
        """
        
        if not self.client:
            return {"cam_report": "Mock CAM Report Generated via Gemini 1.5 Pro. \nData Assessed:\n" + prompt[:500] + "..."}
            
        try:
            response = self.client.models.generate_content(
                model='gemini-1.5-pro',
                contents=prompt
            )
            return {"cam_report": response.text}
        except Exception as e:
            logger.error(f"Error generating CAM with Gemini: {e}")
            return {"cam_report": f"Error generating report: {str(e)}"}
