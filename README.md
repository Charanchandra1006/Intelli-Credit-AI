# Intelli-Credit: Enterprise AI Corporate Credit Appraiser 🏦🚀

**Intelli-Credit** is a production-grade AI Credit Risk Analysis Engine for automated corporate loan appraisals. It ingests annual reports (PDFs), extracts real financial statements, performs credit risk analysis using ML models, and generates a structured **Credit Appraisal Memo (CAM)** — all driven by genuine document data with zero synthetic fallbacks.

> ⚡ **Hardware Adaptive** — automatically uses GPU (RTX 3050, RTX 40xx, etc.) when available. Falls back to CPU seamlessly with no code changes required.

---

## 🏗️ System Architecture — 12-Step Pipeline

```
User Upload (PDF)
       ↓
FastAPI Endpoint  (/analyze-company)
       ↓
Step 1 → Document Processing (PyMuPDF — full PDF scan)
Step 2 → Financial Page Detection (keyword + digit-density scoring)
Step 3 → Table Text Preparation (noise removal, unit preservation)
Step 4 → Structured Financial Extraction (Gemini 2.5 Flash → strict JSON)
Step 5 → Validation (revenue must be non-zero; zero debt is valid)
Step 6 → Feature Engineering & Financial Ratios
Step 7 → Deep Web Intelligence (Tavily + DeBERTa + FinBERT)
Step 8 → Corporate Graph Analysis
Step 9 → XGBoost Credit Risk Scoring (AAA → D)
Step 10 → Fraud Detection (RandomForest anomaly rules)
Step 11 → SHAP Explainability (real ratio-driven factor labels)
Step 12 → Gemini CAM Generation (8-section bank-grade memo)
       ↓
JSON API Response → Next.js Dashboard
```

---

## ✅ Key Design Principles

- **No mock financial outputs** — if extraction fails, the API returns a structured error
- **No synthetic growth rates** — placeholders replaced with `null` when multi-year data is unavailable
- **Smart page selection** — pages are scored by keyword presence + numeric density before sending to Gemini
- **Indian unit handling** — prompt explicitly instructs Gemini to convert Crore/Lakh to absolute numbers
- **Pinecone-aware** — if Pinecone is offline, BGE embedding is skipped entirely (saves 3–4 min of CPU time)
- **Zero-debt companies** — correctly handled; `total_debt = 0` is valid and rewarded in the risk model

---

## 💻 Technology Stack

| Layer                        | Technology                                    |
| ---------------------------- | --------------------------------------------- |
| **Backend Framework**        | FastAPI + Uvicorn                             |
| **Language**                 | Python 3.9+                                   |
| **PDF Processing**           | PyMuPDF (fitz)                                |
| **Financial Extraction LLM** | Google Gemini 2.5 Flash                       |
| **CAM Generation LLM**       | Google Gemini 2.5 Flash                       |
| **Financial NLP**            | ProsusAI FinBERT                              |
| **Legal Risk NLP**           | Microsoft DeBERTa-v3 (zero-shot NLI)          |
| **Embeddings**               | BAAI/bge-large-en                             |
| **Vector Database**          | Pinecone (graceful offline fallback)          |
| **Credit Risk Model**        | XGBoost-style deterministic scoring           |
| **Fraud Detection**          | RandomForest anomaly rules                    |
| **Explainability**           | SHAP (ratio-driven factor labels)             |
| **Web Intelligence**         | Tavily Search API                             |
| **Frontend**                 | Next.js 14, TypeScript, TailwindCSS, Recharts |

---

## 📁 Project Structure

```
AI_Engine/
├── main.py                          # FastAPI app — POST /analyze-company
├── api_interface.py                 # Pipeline wrapper (singleton engine)
├── pipeline_engine.py               # 12-step orchestration engine
│
├── ai_models/
│   ├── document_ai/
│   │   └── parser.py                # PDF parsing, page detection, Gemini extraction, validation
│   └── nlp_models/
│       ├── finbert_analysis.py      # FinBERT financial sentiment
│       └── deberta_classifier.py    # DeBERTa legal risk classification
│
├── research_agent/
│   ├── research_engine.py           # Tavily searches + DeBERTa/FinBERT NLP
│   └── company_graph.py             # Corporate network graph
│
├── risk_models/
│   ├── financial_ratios.py          # D/E, profit margin, ROE, interest coverage, OCF coverage
│   ├── financial_trends.py          # Single/multi-year trend analysis
│   ├── financial_features.py        # Feature vector for fraud engine
│   ├── xgboost_model.py             # Credit risk scoring + AAA–D rating
│   └── random_forest_model.py       # Fraud anomaly detection
│
├── explainability/
│   └── shap_explainer.py            # SHAP-inspired factor labels from real ratios
│
├── cam_generator/
│   └── cam_builder.py               # 8-section Gemini CAM generation
│
├── rag_pipeline/
│   ├── vector_store.py              # Pinecone store (skips if offline)
│   └── retrieval_engine.py          # BGE embedding + semantic chunk retrieval
│
├── embeddings/
│   └── embedding_generator.py       # BAAI/bge-large-en embedder
│
├── utils/
│   ├── logger.py                    # Structured logging
│   └── validators.py                # Output schema validation
│
└── frontend/                        # Next.js 14 dashboard
    ├── src/
    │   ├── components/
    │   │   ├── FinancialCharts.tsx   # Revenue/Profit/Equity/Debt chart (₹ Cr/L/K formatter)
    │   │   ├── RiskGauge.tsx         # Animated risk score gauge
    │   │   ├── ResearchInsights.tsx  # DeBERTa legal intelligence panel
    │   │   └── CAMViewer.tsx         # CAM report renderer + export
    │   ├── types/analysis.ts         # TypeScript API response types
    │   └── lib/api.ts                # fetch wrapper with structured error parsing
    └── ...
```

---

## 🔑 Environment Variables

Create a `.env` file in `D:\AI_Engine\`:

```env
GEMINI_API_KEY=your_google_ai_studio_key
PINECONE_API_KEY=your_pinecone_key       # Optional — system works without it
TAVILY_API_KEY=your_tavily_key           # Optional — falls back to offline mode
HF_TOKEN=your_huggingface_token          # Optional — improves model download speed
```

> **Security**: All keys are `.gitignore`'d. Never commit `.env` to git.

---

## 🚀 Running the System

### First-Time Setup

```bash
# 1. Clone and enter the project
cd D:\AI_Engine

# 2. Create and activate virtual environment
python -m venv venv
venv\Scripts\activate

# 3. Install Python dependencies
pip install -r requirements.txt
pip install PyMuPDF pinecone

# 4. Install frontend dependencies
cd frontend
npm install
cd ..
```

### Start the Servers

**Option A — One command (Windows):**

```bash
start_all.bat
```

**Option B — Two separate terminals:**

Terminal 1 — Backend:

```bash
cd D:\AI_Engine
python -m uvicorn main:app --reload
```

Terminal 2 — Frontend:

```bash
cd D:\AI_Engine\frontend
npm run dev
```

### Access Points

| URL                            | Description                              |
| ------------------------------ | ---------------------------------------- |
| `http://localhost:3000`        | 📊 AI Credit Dashboard (upload PDF here) |
| `http://127.0.0.1:8000`        | 🔌 Backend API info                      |
| `http://127.0.0.1:8000/docs`   | 📖 Swagger interactive API docs          |
| `http://127.0.0.1:8000/health` | ❤️ Health check                          |

---

## 📊 API Response Schema

```json
POST /analyze-company
Content-Type: multipart/form-data

{
  "financial_data": {
    "revenue": 4949000.0,
    "net_profit": 983000.0,
    "total_debt": 0.0,
    "equity": 41788000.0,
    "operating_cash_flow": -303000.0
  },
  "financial_ratios": {
    "debt_to_equity": 0.0,
    "profit_margin": 0.1986,
    "roe": 0.0235,
    "interest_coverage": 0,
    "cash_flow_coverage": 0
  },
  "research_results": {
    "negative_news": 3,
    "litigation_cases": 0,
    "sector_outlook": "low",
    "aggregate_legal_risk_score": 0.25,
    "retrieved_news": ["..."]
  },
  "risk_score": 30,
  "default_probability": 0.036,
  "credit_rating": "AA",
  "fraud_risk": "low",
  "fraud_flags": [],
  "top_risk_factors": ["Low Debt-to-Equity..."],
  "cam_report": "## CREDIT APPRAISAL MEMORANDUM\n...",
  "loan_recommendation": "APPROVE — Standard lending terms applicable."
}
```

**Error Response:**

```json
{
  "status": "failed",
  "error": "Financial extraction failed — revenue is zero or missing.",
  "missing_fields": ["revenue"]
}
```

---

## ⏱️ Performance Profile

| Step               | Time        | Notes                             |
| ------------------ | ----------- | --------------------------------- |
| PDF page detection | < 1s        | PyMuPDF full scan                 |
| Gemini extraction  | ~8s         | API round-trip                    |
| BGE embedding      | ~0s         | **Skipped when Pinecone offline** |
| Tavily research    | ~20s        | 4 async web searches              |
| DeBERTa + FinBERT  | ~10s        | NLP per news article              |
| Gemini CAM         | ~20s        | 8-section memo                    |
| **Total**          | **~60–90s** | With Pinecone offline             |

> With Pinecone connected, BGE embedding adds ~3–4 min but enables full RAG context retrieval for richer CAM reports.

---

## 🐛 Known Limitations & Notes

- **Single-year data only**: Revenue growth is reported as `null` when only one year of data is available in the report. Multi-year trend analysis requires historical tables.
- **Pinecone optional**: The system is fully functional without Pinecone. RAG context retrieval is disabled but financial extraction and CAM generation work normally.
- **Indian PDF format**: Parser is optimized for Indian annual reports using `(₹ in Lakh)` / `(₹ in Crore)` unit conventions.
- **Scanned PDFs**: If a PDF is image-only (scanned), PyMuPDF will return empty text and the system will return a `Financial statements not detected` error. OCR support (DocTR) can be added as a future enhancement.

---

## 📋 Validation Guidelines

| Condition                       | System Behaviour                                             |
| ------------------------------- | ------------------------------------------------------------ |
| Valid PDF with financial tables | ✅ Full pipeline completes, CAM generated                    |
| PDF with no financial keywords  | ❌ Returns `Financial statements not detected`               |
| Revenue extracted as zero       | ❌ Returns `Financial extraction failed` with missing fields |
| Zero debt company               | ✅ Proceeds normally, debt-free bonus applied to risk score  |
| Pinecone offline                | ✅ Embedding skipped, pipeline continues without RAG         |
| Tavily offline                  | ✅ Uses minimal neutral placeholder for research             |
| Gemini rate limited (429)       | ✅ Retries 3× with 10s/20s backoff                           |
