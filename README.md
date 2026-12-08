# Intelli-Credit: Enterprise AI Corporate Credit Underwriting System 🏦

**Intelli-Credit** is a production-grade AI Credit Risk & Loan Underwriting Engine for automated corporate lending decisions. It ingests annual reports (PDFs) and a Credit Application Form (CAF), extracts real financial statements, reconciles declared data against PDF data, computes loan affordability, and generates a structured **Credit Appraisal Memorandum (CAM)** — all driven by genuine document data with zero synthetic fallbacks.

> ⚡ **Hardware Adaptive** — automatically uses GPU (CUDA) when available, falls back to CPU seamlessly.
> 🔁 **Gemini Model Fallback** — tries `gemini-2.5-flash` → `gemini-2.0-flash` → `gemini-flash-latest` when quota is exhausted.
> 📊 **Real-Time Progress** — frontend polls `/progress/{request_id}` every 1.5 s for live step feedback during analysis.

---

## 🏗️ System Architecture

```text
User (Browser)
     │
     ├─ Step 1: Upload Annual Report PDF
     └─ Step 2: Fill Credit Application Form (CAF)
                     │
                     ▼
         POST /analyze-caf   (FastAPI)
                     │
    ┌────────────────┴─────────────────┐
    │  Enterprise AI Pipeline          │
    │  1  DocTR OCR & PDF parsing      │
    │  2  Gemini financial extraction  │
    │  3  GST, MCA & Bank validation   │
    │  4  Financial ratio engine       │
    │  5  RAG legal & litigation logic │
    │  6  FinBERT sentiment analysis   │
    │  7  Web intelligence (Tavily)    │
    │  8  Corporate Network AI         │
    │  9  XGBoost credit risk score    │
    │  10 Circular Trading & Fraud     │
    │  11 Stress Testing & Early Warn  │
    │  12 Gemini CAM generation        │
    └───────────────────────────────────
                     │
    ┌────────────────┴──────────────────────┐
    │  CAF Engine (post-pipeline)           │
    │  ├─ Company profile extraction        │
    │  ├─ Business segment detection        │
    │  └─ Management / board extraction     │
    └───────────────────────────────────────
                     │
    ┌────────────────┴──────────────────────┐
    │  Affordability Engine (5 Phases)      │
    │  Phase 1: Data Reconciliation         │
    │           CAF declared vs PDF values  │
    │  Phase 2: EMI / DSCR calculation      │
    │  Phase 3: LTV (Loan-to-Value)         │
    │  Phase 4: Leverage simulation         │
    │           Debt/EBITDA post-loan       │
    │  Phase 5: Final Credit Decision       │
    │           APPROVE / CONDITIONAL /     │
    │           REJECT                      │
    └───────────────────────────────────────
                     │
                     ▼
      JSON Response → Next.js Dashboard (7-Section UI)
```

---

## 📋 API Endpoints

| Method | Endpoint                 | Description                                            |
| ------ | ------------------------ | ------------------------------------------------------ |
| `POST` | `/analyze-company`       | PDF-only analysis (no CAF)                             |
| `POST` | `/analyze-caf`           | Full CAF + PDF analysis with reconciliation & decision |
| `GET`  | `/progress/{request_id}` | Real-time pipeline progress polling                    |
| `GET`  | `/health`                | Health check + version                                 |
| `GET`  | `/`                      | API info                                               |
| `GET`  | `/docs`                  | Swagger interactive docs                               |

---

## ✅ Key Design Principles

- **No mock financial outputs** — if extraction fails, the API returns a structured error
- **No synthetic growth rates** — `revenue_growth = null` when multi-year data unavailable
- **Gemini model fallback chain** — `gemini-2.5-flash` → `gemini-2.0-flash` → `gemini-flash-latest` on 429 quota errors
- **Smart page selection** — 3-bucket strategy (P&L / BS / CF) ensures balanced data extraction
- **Indian unit handling** — Crore/Lakh automatically converted to absolute rupees
- **Pinecone-optional** — RAG embedding skipped gracefully when Pinecone is offline
- **Zero-debt companies** — `total_debt = 0` is valid and rewarded in risk scoring
- **Data reconciliation** — CAF declared revenue vs PDF extracted revenue cross-checked; >10% mismatch raises `HIGH_RISK_DATA_MISMATCH` fraud flag

---

## 💻 Technology Stack

| Layer                        | Technology                                       |
| ---------------------------- | ------------------------------------------------ |
| **Backend Framework**        | FastAPI + Uvicorn                                |
| **Language**                 | Python 3.10+                                     |
| **PDF Processing & OCR**     | PyMuPDF + pdfplumber + **DocTR OCR**             |
| **Financial Extraction LLM** | Google Gemini 2.5 / 2.0 / Flash-Latest (fallback) |
| **CAM Generation LLM**       | Google Gemini 2.5 / 2.0 / Flash-Latest (fallback) |
| **Financial NLP**            | ProsusAI FinBERT                                 |
| **External Data Oracles**    | MCA, GST, Litigation, Bank Statement Analyzers   |
| **Embeddings**               | BAAI/bge-large-en                                |
| **Vector Database**          | Pinecone (graceful offline fallback)             |
| **Credit Risk & Stress Test**| Rule-Based Scorecard (v1) + Macro Stress Testing|
| **Fraud & Network AI**       | Circular Trading, Corporate Network Mapping      |
| **Explainability**           | Rule-based ratio-driven factor labels            |
| **Web Intelligence**         | Tavily Search API                                |
| **Frontend**                 | Next.js 14, TypeScript, TailwindCSS, Recharts    |

---

## 📁 Project Structure

```
AI_Engine/
├── main.py                           # FastAPI app — /analyze-company, /analyze-caf, /progress
├── api_interface.py                  # Pipeline wrapper (singleton engine + progress passthrough)
├── pipeline_engine.py                # 12-step orchestration engine with progress.update() calls
│
├── caf_engine/
│   └── caf_extractor.py              # PDF → company profile, segments, board, ratios, risk flags
│
├── risk_models/
│   ├── affordability_engine.py       # 5-phase loan affordability + credit decision engine
│   ├── financial_ratios.py           # D/E, margin, ROE, interest coverage, revenue growth
│   ├── financial_trends.py           # Single/multi-year trend analysis
│   ├── financial_features.py         # Feature vector for fraud engine
│   ├── xgboost_model.py              # Credit risk scoring + AAA–D rating
│   └── random_forest_model.py        # Fraud anomaly detection
│
├── ai_models/
│   ├── document_ai/
│   │   └── parser.py                 # PDF parsing, 3-bucket page selection, Gemini extraction
│   └── nlp_models/
│       ├── finbert_analysis.py       # FinBERT financial sentiment
│       └── deberta_classifier.py     # DeBERTa legal risk classification
│
├── cam_generator/
│   └── cam_builder.py                # 9-section bank-grade CAM (Gemini + local fallback)
│
├── research_agent/
│   ├── research_engine.py            # Tavily + DeBERTa/FinBERT news analysis
│   └── company_graph.py              # Corporate network graph mapping
│
├── rag_pipeline/
│   ├── vector_store.py               # Pinecone store (skips gracefully if offline)
│   └── retrieval_engine.py           # BGE embedding + semantic chunk retrieval
│
├── embeddings/
│   └── embedding_generator.py        # BAAI/bge-large-en (GPU batch=16, CPU batch=4)
│
├── explainability/
│   └── shap_explainer.py             # SHAP-inspired factor labels from real ratios
│
├── utils/
│   ├── device.py                     # GPU/CPU auto-detection (KMP_DUPLICATE_LIB_OK + HF fixes)
│   ├── progress.py                   # In-memory pipeline progress tracker (12 steps)
│   ├── structured_inputs.py          # CSV/JSON parsers for optional GST & bank statements
│   ├── logger.py                     # Structured logging
│   └── validators.py                 # Output schema validation
│
├── tests/                            # Pytest unit/API suite & manual integration scripts
├── scripts/                          # Diagnostic & model listing utilities
├── docs/                             # Detailed project report & presentation deck
├── sample_docs/                      # Local sample PDFs (gitignored)
│
└── frontend/                         # Next.js 14 dashboard
    └── src/
        ├── app/
        │   ├── upload/page.tsx        # 4-step guide + CAF upload wizard
        │   └── analysis/page.tsx      # Full 7-section dashboard with sticky header
        ├── components/
        │   ├── CAFUploadForm.tsx      # 2-step wizard: PDF upload → CAF loan details
        │   ├── FullDashboard.tsx      # All 7 dashboard sections
        │   ├── AnalysisProgress.tsx   # Real-time step indicator (12 dots + progress bar)
        │   ├── CAMViewer.tsx          # CAM renderer + Print + Export .txt
        │   ├── FinancialCharts.tsx    # Bar chart (₹ formatter)
        │   ├── RiskGauge.tsx          # Animated risk gauge
        │   └── ResearchInsights.tsx   # Legal intelligence panel
        ├── types/analysis.ts          # Full TypeScript types incl. CAF/reconciliation/decision
        └── lib/api.ts                 # fetch wrapper with structured error parsing
```

---

## 🔑 Environment Variables

Create `.env` in `D:\AI_Engine\`:

```env
GEMINI_API_KEY=your_google_ai_studio_key
PINECONE_API_KEY=your_pinecone_key         # Optional — system fully works without it
TAVILY_API_KEY=your_tavily_key             # Optional — falls back to offline mode
HF_TOKEN=your_huggingface_token            # Optional — improves model download speed only
INTELLI_CREDIT_API_KEY=your_secret_key     # Optional — enables X-API-Key auth on endpoints
```

> **Security**: All keys are `.gitignore`'d. Never commit `.env` to git.
> **HuggingFace Token**: NOT required. All models (FinBERT, DeBERTa, BGE) are public. `HF_TOKEN` only improves first-time download speed.
> **Gemini Quota**: Free tier = 20 requests/day per model. System auto-falls back: `gemini-2.5-flash` → `gemini-2.0-flash` → `gemini-flash-latest`. Use a paid API key for production.

---

## 🚀 Running the System

### First-Time Setup

```bash
# 1. Enter project directory
cd D:\AI_Engine

# 2. Create and activate virtual environment
python -m venv venv
venv\Scripts\activate

# 3. Install Python dependencies
pip install -r requirements.txt

# 4. Install frontend dependencies
cd frontend
npm install recharts framer-motion
npm install
cd ..
```

### Start the Servers

**Option A — One command (Windows):**

```bat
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

| URL                                   | Description                     |
| ------------------------------------- | ------------------------------- |
| `http://localhost:3000/upload`        | 📤 Upload PDF + fill CAF form   |
| `http://localhost:3000/analysis`      | 📊 7-section credit dashboard   |
| `http://127.0.0.1:8000/docs`          | 📖 Swagger interactive API docs |
| `http://127.0.0.1:8000/health`        | ❤️ Health check                 |
| `http://127.0.0.1:8000/progress/{id}` | 🔄 Real-time pipeline progress  |

---

## 🧭 User Flow

```text
1. Open http://localhost:3000/upload
2. Step 1 — Upload annual report PDF + enter company name
3. At this stage, you have two options:
    Option A: Click "Skip CAF & Analyze PDF Only" for direct analysis.
    Option B: Click "Continue to Loan Details" to proceed to Step 2.
4. Step 2 (Optional) — Fill CAF:
             • Declared Revenue & Debt
             • Loan amount, tenure, interest rate, collateral
5. Click "Run Full Credit Analysis"
6. Progress tracker shows 12 real-time steps (~60-90s)
7. Dashboard loads with:
             • Risk Overview (score, rating, default prob)
             • Financial Health (charts + ratios)
             • Data Integrity (CAF vs PDF reconciliation)
             • Loan Affordability (DSCR, LTV, D/EBITDA)
             • Credit Decision (APPROVE / CONDITIONAL / REJECT)
             • Legal & Sentiment Intelligence
             • Credit Appraisal Memorandum (downloadable)
```

---

## 📊 API Request & Response

### POST /analyze-caf

```text
Content-Type: multipart/form-data

Fields:
  file                    PDF annual report
  company_name            string
  request_id              string (client-generated UUID hex — for progress polling)
  declared_revenue        number (₹)
  declared_debt           number (₹)
  requested_loan_amount   number (₹)
  tenure_months           int    (default: 60)
  interest_rate_percent   float  (default: 10.0)
  collateral_value        number (₹)
  field_notes             string (optional — credit officer site-visit notes)
  gst_file                file   (optional — GST returns CSV/JSON)
  bank_file               file   (optional — bank statement CSV/JSON)
```

```json
{
  "financial_data": {
    "revenue": 9000000000000,
    "net_profit": 790000000000,
    "ebitda": 1500000000000,
    "total_debt": 3200000000000,
    "equity": 6500000000000,
    "operating_cash_flow": 950000000000
  },
  "financial_ratios": {
    "debt_to_equity": 0.49,
    "profit_margin": 0.0878,
    "roe": 0.1215,
    "interest_coverage": 4.2,
    "revenue_growth": 0.112
  },
  "company_profile": {
    "company_name": "Reliance Industries Ltd",
    "industry": "Conglomerate",
    "headquarters": "Mumbai, India",
    "year_of_incorporation": 1973
  },
  "segments": ["Oil to Chemicals", "Retail", "Digital Services", "Media"],
  "management": [
    { "name": "Mukesh Ambani", "designation": "Chairman & Managing Director" }
  ],
  "reconciliation": {
    "items": [
      {
        "field": "Revenue",
        "caf_value": 9000000000000,
        "pdf_value": 8997430000000,
        "difference_pct": "+0.0%",
        "status": "OK"
      }
    ],
    "fraud_flags": [],
    "fraud_level": "LOW"
  },
  "affordability": {
    "emi": 1060728151,
    "annual_debt_service": 12728737812,
    "dscr": 1.179,
    "dscr_status": "RISKY",
    "ltv": 0.667,
    "ltv_status": "MODERATE",
    "debt_to_ebitda": 5.47
  },
  "decision": {
    "credit_decision": "CONDITIONAL APPROVAL",
    "decision_rationale": "DSCR=1.18 — tight serviceability; post-loan D/EBITDA=5.5x — monitor leverage",
    "fraud_flag": "LOW",
    "dscr": 1.179,
    "ltv": 0.667
  },
  "risk_score": 35,
  "credit_rating": "A",
  "default_probability": 0.042,
  "fraud_risk": "Low",
  "cam_report": "CREDIT APPRAISAL MEMORANDUM\n\n1. BORROWER OVERVIEW\n...",
  "loan_recommendation": "CONDITIONAL APPROVAL — subject to additional collateral"
}
```

---

## ⏱️ Performance Profile

| Step                | Time        | Notes                                 |
| ------------------- | ----------- | ------------------------------------- |
| PDF page detection  | < 1s        | PyMuPDF full scan, 3-bucket selection |
| Gemini extraction   | ~8–15s      | API round-trip (2.5-flash preferred)  |
| CAF + affordability | < 1s        | Local computation                     |
| BGE embedding       | ~0s         | **Skipped when Pinecone offline**     |
| Tavily research     | ~20s        | 4 async web searches                  |
| DeBERTa + FinBERT   | ~10s        | NLP per article on CPU                |
| Gemini CAM          | ~20s        | 9-section bank-grade memo             |
| **Total**           | **~60–90s** | Pinecone offline, CPU mode            |

---

## 🔄 Real-Time Progress Steps

The frontend polls `GET /progress/{request_id}` every 1.5 seconds during analysis:

| Step | Label                                   |
| ---- | --------------------------------------- |
| 1    | Detecting financial statement pages     |
| 2    | Extracting financial data via Gemini AI |
| 3    | Validating extracted figures            |
| 4    | Computing financial ratios              |
| 5    | Retrieving RAG legal/industry context   |
| 6    | Analyzing financial sentiment (FinBERT) |
| 7    | Running deep web intelligence research  |
| 8    | Building corporate network graph        |
| 9    | Scoring credit risk (rule-based scorecard) |
| 10   | Running fraud/anomaly detection            |
| 11   | Generating risk factor explanations        |
| 12   | Generating Credit Appraisal Memo        |

---

## 📈 Affordability Engine — Thresholds

### DSCR (Debt Service Coverage Ratio)

| Value     | Status                          |
| --------- | ------------------------------- |
| ≥ 1.5     | ✅ SAFE — strong serviceability |
| 1.2 – 1.5 | 🟡 MODERATE — adequate          |
| 1.0 – 1.2 | 🔶 RISKY — tight margin         |
| < 1.0     | ❌ REJECT — loan unserviceable  |

### LTV (Loan-to-Value)

| Value  | Status                                          |
| ------ | ----------------------------------------------- |
| < 60%  | ✅ SAFE — well secured                          |
| 60–80% | 🟡 MODERATE — additional collateral recommended |
| > 80%  | ❌ HIGH RISK — undercollateralised              |

### Data Reconciliation

| Variance | Action                                         |
| -------- | ---------------------------------------------- |
| < 5%     | ✅ OK                                          |
| 5–10%    | 🟡 WARNING                                     |
| > 10%    | ❌ FLAG — credit rating downgrade + fraud flag |

---

## 🐛 Known Limitations

- **Free Gemini Quota**: Free tier = 20 requests/day per model. System falls back across 3 models but production use requires a paid API key.
- **Indian PDF format**: Parser optimized for `(₹ in Lakh)` / `(₹ in Crore)` unit conventions. International reports may need prompt tuning.
- **Single-year data**: Revenue growth is `null` when only one year of data exists in the report.
- **Pinecone optional**: RAG context retrieval disabled without Pinecone but all other pipeline steps work normally.

---

## ✔️ Validation Behaviour

| Condition                       | System Behaviour                                     |
| ------------------------------- | ---------------------------------------------------- |
| Valid PDF with financial tables | ✅ Full pipeline, CAM generated                      |
| PDF with no financial keywords  | ❌ `Financial statements not detected`               |
| Revenue extracted as zero       | ❌ `Financial extraction failed` with missing fields |
| Zero-debt company               | ✅ Proceeds normally, debt-free bonus applied        |
| CAF revenue mismatch > 10%      | ⚠️ `HIGH_RISK_DATA_MISMATCH` flag, rating downgraded |
| DSCR < 1.0                      | ❌ `REJECT` decision output                          |
| Pinecone offline                | ✅ Embedding skipped, pipeline continues             |
| Tavily offline                  | ✅ Neutral research placeholder                      |
| Gemini 429 (quota exhausted)    | ✅ Tries 2.0-flash, then flash-latest automatically  |
| All Gemini models exhausted     | ⚠️ Local structured CAM generated as fallback        |
