# Intelli-Credit: AI-Powered Corporate Credit Decisioning Engine

Intelli-Credit is a state-of-the-art AI Intelligence Layer for an automated corporate loan appraisal system. It ingests financial documents, runs continuous online intelligence checks, calculates risk vectors using Machine Learning, detects fraud anomalies, and seamlessly synthesizes it all into a **Credit Appraisal Memo (CAM)** using Generative AI.

Designed for scalability, this repository provides self-contained endpoints explicitly decoupled for clean integration with backend frameworks like FastAPI.

## 🚀 What We Have Built So Far

We have fully designed and implemented the central **AI Orchestration Pipeline** along with eight highly specialized sub-modules. Each module exposes structured dictionaries for JSON API standardization.

### 1. Central Pipeline Orchestrator (`pipeline_engine.py` & `api_interface.py`)

- Acts as the central brain controlling the entire execution sequence.
- Implements strict validation schemas to guarantee stable backend interactions (`utils/validators.py`).
- Introduces execution caching so expensive LLM requests and OCR tasks are not repeated for duplicate company queries.
- Wraps error handling aggressively: if any ML model falls offline, the pipeline gracefully falls back to mock representations without crashing the main application.

### 2. Document Intelligence Engine (`ai_models/document_ai/parser.py`)

- **Purpose**: Extracts raw financial values and tabular data from corporate PDFs.
- **Tech Stack**: Ready for `DocTR` (OCR) and `LayoutLMv3` (Table structures). currently mocked for structured JSON extraction.

### 3. Financial Sentiment Analysis (`ai_models/nlp_models/finbert_analysis.py`)

- **Purpose**: Analyzes financial and conversational text to weigh operational health directly from corporate remarks.
- **Model**: HuggingFace `ProsusAI/finbert`.

### 4. Research Intelligence Agent (`research_agent/research_engine.py` & `deberta_classifier.py`)

- **Purpose**: Orchestrates automated web scraping to find news, trends, and promoter reviews.
- **ML Integration**: All acquired news chunks are parsed through `microsoft/deberta-v3-base` to classify potential active legal threats and regulatory litigation signals automatically.

### 5. Retrieval-Augmented Generation (RAG) (`embeddings/` & `rag_pipeline/`)

- **Purpose**: Provides vector-grounded memory for research findings ensuring LLM analysis is driven by exact facts, minimizing hallucination.
- **Models & Tools**: Embeddings generated via `BAAI/bge-large-en` and managed in a highly available `Pinecone` Vector Database.

### 6. Risk Scoring & Feature Engineering (`risk_models/`)

- **Financial Engineering**: Calculates standard lending metrics (Debt-to-Equity, Profit Margins, Current Ratios) via `Pandas` and `Numpy`.
- **Credit Risk Model**: Standardized `XGBoost` model for calculating the Default Probability.
- **Fraud Detection Engine**: `Random Forest Classifier` modeled to predict structural anomalies and unusual financial behavior.

### 7. Explainable AI (`explainability/shap_explainer.py`)

- **Purpose**: Translates the complex gradient trees of XGBoost into human-readable lending rationales using `SHAP` and `LIME` (to comply with lending transparency regulations).

### 8. Final Report Generation (`cam_generator/cam_builder.py`)

- **Purpose**: Consolidates all preceding pipeline JSON data and synthesizes a professional, multi-section CAM document ready for human loan-officer review.
- **Model**: `Gemini 1.5 Pro` (via the latest `google-genai` pip SDK).

---

## 🛠️ Next Steps & Roadmap

What we want to accomplish next to push this system to production readiness:

**1. FastAPI Backend Integration**

- Import `api_interface.run_credit_analysis()` into a FastAPI router.
- Implement async API processing and background Celery task workers to manage heavy inference without blocking the UI.

**2. ML Model Weights Activation**

- Replace all simulation mocks in `XGBoost` and `Random Forest` with trained `.pkl` / `.json` binary files.

**3. Complex PDF Processing Activation**

- Initialize the PyMuPDF/DocTR ingestion logic over a live sample PDF bucket.
- Improve LayoutLMv3 coordinate bounding box logic for deeply nested financial tables.

**4. RAG Optimization**

- Implement semantic chunking for the text before passing them into the BGE-Large embedding model.
- Configure hybrid search (BM25 + Dense Vectors) on Pinecone for higher accuracy.

**5. Logging & APM**

- Shift `utils.logger` outputs to OpenTelemetry for DataDog or ELK Stack tracking to monitor model inference times in real-time.

---

## 📦 Requirements & Installation

A comprehensive `requirements.txt` is provided. The environment runs on Python 3.9+.

### Installation

1. Create a virtual environment:

   ```bash
   python -m venv venv
   source venv/bin/activate  # On Windows use: venv\Scripts\activate
   ```

2. Install dependencies:

   ```bash
   pip install -r requirements.txt
   ```

3. Configure Environment Variables (create a `.env` file):

   ```env
   GEMINI_API_KEY="your_api_key_here"
   PINECONE_API_KEY="your_pinecone_key_here"
   ```

4. Run the Pipeline Test:
   ```bash
   python test_pipeline.py
   ```
   _(Note: Initial runs will be slow as HuggingFace downloads FinBERT, DeBERTa, and BGE models. Expect a multi-gigabyte download strictly during the first boot)._
"# AI_Engine" 
