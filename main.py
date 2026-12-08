"""
FastAPI Application — Intelli-Credit AI Engine
POST /analyze-company  — Accepts PDF + company name, returns full credit analysis JSON.
GET  /health           — Health check
GET  /                 — API info

Security: requires X-API-Key header. Set INTELLI_CREDIT_API_KEY in .env.
"""
# ── Windows OpenMP conflict fix ───────────────────────────────────────────────
# Must be set BEFORE any torch/numpy/transformers import.
import os
os.environ["KMP_DUPLICATE_LIB_OK"] = "TRUE"
os.environ["OMP_NUM_THREADS"] = "1"
os.environ.setdefault("HF_HUB_DISABLE_XET", "1")
os.environ.setdefault("HF_HUB_DISABLE_SYMLINKS_WARNING", "1")
# ─────────────────────────────────────────────────────────────────────────────

import re
import uuid
import time
from contextlib import asynccontextmanager
from typing import Dict, Any, Optional
from utils.structured_inputs import parse_gst_bytes, parse_bank_bytes

from fastapi import FastAPI, File, UploadFile, Form, HTTPException, Security, Depends
from fastapi.concurrency import run_in_threadpool
from fastapi.middleware.cors import CORSMiddleware
from fastapi.security.api_key import APIKeyHeader
from pydantic import BaseModel
from dotenv import load_dotenv

load_dotenv()

from api_interface import run_credit_analysis
from db.database import init_db
from db.repository import (
    persist_analysis_run,
    list_applications,
    get_application_detail,
    override_application_decision,
)
import utils.progress as prog
from utils.logger import get_logger

logger = get_logger(__name__)

# ── API Key Auth ──────────────────────────────────────────────────────────────
API_KEY_ENV      = os.getenv("INTELLI_CREDIT_API_KEY", "")
API_KEY_HEADER   = APIKeyHeader(name="X-API-Key", auto_error=False)
AUTH_ENABLED     = bool(API_KEY_ENV)   # Disabled if env var not set (local dev)

async def verify_api_key(api_key: str = Security(API_KEY_HEADER)):
    """Validates X-API-Key header. Bypassed if INTELLI_CREDIT_API_KEY is not configured."""
    if not AUTH_ENABLED:
        return  # Dev mode — no key required
    if not api_key or api_key != API_KEY_ENV:
        raise HTTPException(
            status_code=401,
            detail="Invalid or missing API key. Provide X-API-Key header."
        )
# ─────────────────────────────────────────────────────────────────────────────

@asynccontextmanager
async def lifespan(_app: FastAPI):
    init_db()
    yield


app = FastAPI(
    title="Intelli-Credit AI Engine",
    description="Production-grade AI Credit Risk Analysis Engine for corporate loan appraisals.",
    version="3.0.0",
    docs_url="/docs",
    redoc_url="/redoc",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:3000", "http://127.0.0.1:3000"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*", "X-API-Key"],
)


@app.get("/")
async def root():
    return {
        "name": "Intelli-Credit AI Engine",
        "version": "3.0.0",
        "status": "running",
        "auth_enabled": AUTH_ENABLED,
        "docs": "http://127.0.0.1:8000/docs",
        "health": "http://127.0.0.1:8000/health",
        "analyze": "POST http://127.0.0.1:8000/analyze-company"
    }


@app.get("/health")
async def health():
    return {
        "status": "ok",
        "version": "3.0.0",
        "auth_enabled": AUTH_ENABLED,
        "database": "neondb",
    }


@app.get("/progress/{request_id}")
async def get_progress(request_id: str):
    """
    Poll this endpoint every 1-2 seconds while analysis runs.
    Returns current pipeline step, label, and % complete.
    """
    state = prog.get(request_id)
    if not state:
        raise HTTPException(status_code=404, detail="Request ID not found.")
    return state


MAX_PDF_BYTES = 50 * 1024 * 1024        # 50 MB
MAX_STRUCTURED_BYTES = 10 * 1024 * 1024 # 10 MB
TEMP_UPLOAD_DIR = "temp"


async def _save_validated_pdf(upload: UploadFile, request_id: str) -> str:
    """Validate PDF magic bytes + size limit, sanitize filename, and save into temp/."""
    os.makedirs(TEMP_UPLOAD_DIR, exist_ok=True)
    raw_name = os.path.basename(upload.filename or "upload.pdf")
    safe_name = re.sub(r"[^A-Za-z0-9._-]", "_", raw_name) or "upload.pdf"
    dest_path = os.path.join(TEMP_UPLOAD_DIR, f"temp_{request_id}_{safe_name}")

    total = 0
    first_chunk = True
    try:
        with open(dest_path, "wb") as out:
            while True:
                chunk = await upload.read(1024 * 1024)
                if not chunk:
                    break
                if first_chunk:
                    if not chunk.startswith(b"%PDF"):
                        raise HTTPException(status_code=400, detail="Invalid PDF file (missing %PDF header).")
                    first_chunk = False
                total += len(chunk)
                if total > MAX_PDF_BYTES:
                    raise HTTPException(status_code=413, detail="PDF file exceeds 50 MB size limit.")
                out.write(chunk)
        if first_chunk:
            raise HTTPException(status_code=400, detail="Uploaded PDF file is empty.")
        return dest_path
    except HTTPException:
        _safe_delete(dest_path)
        raise
    except Exception:
        _safe_delete(dest_path)
        raise


@app.post("/analyze-company", response_model=Dict[str, Any])
async def analyze_company(
    company_name: str = Form(...),
    file: UploadFile = File(...),
    request_id: str = Form(""),        # frontend sends its own ID so polling matches
    field_notes: str = Form(""),
    _: None = Depends(verify_api_key)
):
    """
    Synchronous analysis endpoint.
    Tip: generate a request_id on the client, send it as a form field,
    then poll GET /progress/{request_id} every 1.5s while this runs.

    Headers:
      X-API-Key: <key>   (if INTELLI_CREDIT_API_KEY set in .env)

    Body (multipart/form-data):
      company_name: string
      file: PDF
      request_id: string (optional — generated server-side if omitted)
    """
    if file.content_type not in ("application/pdf", "application/octet-stream"):
        raise HTTPException(status_code=400, detail="Only PDF files accepted.")
    if not company_name.strip():
        raise HTTPException(status_code=400, detail="company_name cannot be empty.")

    # Use frontend-provided ID so polling works; fall back to server-generated
    if not request_id or len(request_id) < 8:
        request_id = uuid.uuid4().hex
    prog.init(request_id, company_name.strip())

    logger.info(f"Received request for {company_name} — file: {file.filename} — id: {request_id}")
    temp_file_path = ""

    try:
        temp_file_path = await _save_validated_pdf(file, request_id)

        result = await run_in_threadpool(
            run_credit_analysis,
            document_path=temp_file_path,
            company_name=company_name.strip(),
            request_id=request_id,
            field_notes=field_notes,
        )

        if result.get("status") in ("error", "failed"):
            err_msg = result.get("message") or result.get("error") or "Analysis failed"
            logger.error(f"Analysis failed: {err_msg}")
            raise HTTPException(
                status_code=422,
                detail={
                    "error": err_msg,
                    "detail": result.get("detail", ""),
                    "missing_fields": result.get("missing_fields", [])
                }
            )

        result["request_id"] = request_id
        try:
            ids = await run_in_threadpool(
                persist_analysis_run,
                request_id=request_id,
                company_name=company_name.strip(),
                mode="pdf_only",
                pdf_path=temp_file_path,
                pdf_filename=file.filename or "upload.pdf",
                result=result,
            )
            result.update(ids)
        except Exception as db_err:
            logger.error(f"DB persistence warning (/analyze-company): {db_err}", exc_info=True)
        return result

    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Unexpected error: {e}", exc_info=True)
        raise HTTPException(status_code=500, detail=str(e))

    finally:
        _safe_delete(temp_file_path)


def _safe_delete(path: str) -> None:
    """Delete temp file with one retry on Windows file-lock."""
    if not os.path.exists(path):
        return
    try:
        os.remove(path)
    except PermissionError:
        time.sleep(1.0)
        try:
            os.remove(path)
        except Exception:
            logger.warning(f"Could not delete temp file: {path}")


@app.post("/analyze-caf", response_model=Dict[str, Any])
async def analyze_caf(
    # PDF upload
    file: UploadFile = File(...),
    # Company info
    company_name: str = Form(...),
    request_id: str = Form(""),
    # CAF financial fields
    declared_revenue: float = Form(0),
    declared_debt: float = Form(0),
    requested_loan_amount: float = Form(...),
    tenure_months: int = Form(60),
    interest_rate_percent: float = Form(10.0),
    collateral_value: float = Form(0),
    # Optional due diligence & structured uploads
    field_notes: str = Form(""),
    gst_file: Optional[UploadFile] = File(None),
    bank_file: Optional[UploadFile] = File(None),
    _: None = Depends(verify_api_key)
):
    """
    Combined annual-report + CAF analysis endpoint.

    The CAF engine runs in two phases:
      Phase A (pre-pipeline): compute reconciliation + affordability from
                              declared CAF inputs vs PDF extraction so that
                              those signals are available to the risk model.
      Phase B (pipeline):     run the full 12-step analysis with CAF signals
                              injected into Steps 9 (risk) and 10 (fraud).
      Phase C (post-pipeline):enrich response with company profile, segments,
                              management, and final credit decision.

    Body (multipart/form-data):
      file:                   PDF annual report
      company_name:           string
      request_id:             string (client UUID hex — for progress polling)
      declared_revenue:       number (₹)
      declared_debt:          number (₹)
      requested_loan_amount:  number (₹)  required
      tenure_months:          int    (default 60)
      interest_rate_percent:  float  (default 10.0)
      collateral_value:       number (₹)
    """
    if file.content_type not in ("application/pdf", "application/octet-stream"):
        raise HTTPException(status_code=400, detail="Only PDF files are accepted.")

    if not company_name.strip():
        raise HTTPException(status_code=400, detail="company_name cannot be empty.")

    if not request_id or len(request_id) < 8:
        request_id = uuid.uuid4().hex
    prog.init(request_id, company_name.strip())

    temp_file_path = ""

    try:
        temp_file_path = await _save_validated_pdf(file, request_id)

        from caf_engine.caf_extractor import CAFExtractor
        from risk_models.affordability_engine import AffordabilityEngine

        # ── Phase A: Extract non-financial CAF metadata (profile, segments, management)
        # Financial reconciliation & affordability are computed inside the pipeline
        # immediately after Step 3 using the authoritative 3-bucket Gemini extraction.
        extractor  = CAFExtractor()
        caf_result = await run_in_threadpool(extractor.extract, temp_file_path, skip_financials=True)

        caf_input = {
            "declared_revenue":       declared_revenue,
            "declared_debt":          declared_debt,
            "requested_loan_amount":  requested_loan_amount,
            "tenure_months":          tenure_months,
            "interest_rate_percent":  interest_rate_percent,
            "collateral_value":       collateral_value,
        }

        gst_data = None
        bank_data = None
        transactions = []
        extra_docs = []
        if gst_file and gst_file.filename:
            try:
                gst_raw = await gst_file.read()
                if len(gst_raw) > MAX_STRUCTURED_BYTES:
                    raise HTTPException(status_code=413, detail="GST file exceeds 10 MB size limit.")
                parsed_gst, gst_txs = parse_gst_bytes(gst_raw, gst_file.filename)
                if parsed_gst:
                    gst_data = parsed_gst
                transactions.extend(gst_txs)
                extra_docs.append({"type": "gst_return", "filename": gst_file.filename, "bytes": gst_raw})
            except HTTPException:
                raise
            except Exception as parse_err:
                raise HTTPException(status_code=400, detail=f"Invalid GST file: {parse_err}")

        if bank_file and bank_file.filename:
            try:
                bank_raw = await bank_file.read()
                if len(bank_raw) > MAX_STRUCTURED_BYTES:
                    raise HTTPException(status_code=413, detail="Bank statement file exceeds 10 MB size limit.")
                parsed_bank, bank_txs = parse_bank_bytes(bank_raw, bank_file.filename)
                if parsed_bank:
                    bank_data = parsed_bank
                transactions.extend(bank_txs)
                extra_docs.append({"type": "bank_statement", "filename": bank_file.filename, "bytes": bank_raw})
            except HTTPException:
                raise
            except Exception as parse_err:
                raise HTTPException(status_code=400, detail=f"Invalid bank statement file: {parse_err}")

        # ── Phase B: Full 12-step pipeline with CAF signals ───────────────
        pipeline_result = await run_in_threadpool(
            run_credit_analysis,
            document_path=temp_file_path,
            company_name=company_name.strip(),
            request_id=request_id,
            caf_data=caf_input,
            field_notes=field_notes,
            gst_data=gst_data,
            bank_data=bank_data,
            transactions=transactions or None,
        )

        if pipeline_result.get("status") in ("error", "failed"):
            raise HTTPException(
                status_code=422,
                detail={
                    "message": pipeline_result.get("message", "Pipeline failed"),
                    "detail":  pipeline_result.get("detail", ""),
                    "missing_fields": pipeline_result.get("missing_fields", []),
                }
            )

        # ── Phase C: Use authoritative reconciliation, affordability & decision ──
        afford_engine = AffordabilityEngine()
        pdf_financials = dict(pipeline_result.get("financial_data", {}))
        reconciliation_final = pipeline_result.get("reconciliation") or afford_engine.reconcile(caf_input, pdf_financials)
        affordability_final  = pipeline_result.get("affordability")  or afford_engine.compute_affordability(caf_input, pdf_financials)
        decision = pipeline_result.get("decision") or afford_engine.final_decision(
            reconciliation=reconciliation_final,
            affordability=affordability_final,
            existing_risk_score=pipeline_result.get("risk_score", 50),
            existing_fraud_risk=pipeline_result.get("fraud_risk", "low"),
        )

        prog.complete(request_id)

        er = pipeline_result.get("entity_resolution") or {}
        profile = dict(caf_result["company_profile"])
        if not profile.get("company_name") or profile["company_name"] == "Unknown":
            profile["company_name"] = er.get("legal_name") or company_name.strip()
        if (not profile.get("industry") or profile["industry"] == "Unknown") and er.get("industry"):
            profile["industry"] = er["industry"]
        if (not profile.get("headquarters") or profile["headquarters"] == "Unknown") and er.get("registered_office"):
            profile["headquarters"] = er["registered_office"]
        if not profile.get("year_of_incorporation") and er.get("year_of_incorporation"):
            profile["year_of_incorporation"] = er["year_of_incorporation"]
        for id_key in ("cin", "pan", "gstin"):
            if er.get(id_key):
                profile[id_key] = er[id_key]

        resolved_mgmt = er.get("directors") or caf_result["management"]

        final_response = {
            **pipeline_result,
            "request_id":       request_id,
            # CAF enrichments (merged with Phase 2 Entity Resolution)
            "caf_data":         caf_input,
            "company_profile":  profile,
            "segments":         caf_result["segments"],
            "management":       resolved_mgmt,
            "caf_risk_flags":   caf_result["risk_flags"],
            # Reconciliation + affordability + unified decision
            "reconciliation":   reconciliation_final,
            "affordability":    affordability_final,
            "decision":         decision,
        }
        try:
            ids = await run_in_threadpool(
                persist_analysis_run,
                request_id=request_id,
                company_name=company_name.strip(),
                mode="caf",
                pdf_path=temp_file_path,
                pdf_filename=file.filename or "upload.pdf",
                result=final_response,
                caf_data=caf_input,
                extra_docs=extra_docs,
            )
            final_response.update(ids)
        except Exception as db_err:
            logger.error(f"DB persistence warning (/analyze-caf): {db_err}", exc_info=True)
        return final_response

    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"/analyze-caf error: {e}", exc_info=True)
        prog.fail(request_id, str(e))
        raise HTTPException(status_code=500, detail={"message": str(e)})
    finally:
        _safe_delete(temp_file_path)


class OverrideRequest(BaseModel):
    reviewer: str
    override_decision: str
    override_reason: str


@app.get("/applications")
async def get_applications(limit: int = 50, _: None = Depends(verify_api_key)):
    """List persisted credit applications and decisions."""
    apps = await run_in_threadpool(list_applications, limit=min(max(limit, 1), 200))
    return {"applications": apps}


@app.get("/applications/{application_id}")
async def get_application(application_id: int, _: None = Depends(verify_api_key)):
    """Retrieve a persisted credit application with financials, findings, sources, and decision."""
    detail = await run_in_threadpool(get_application_detail, application_id)
    if not detail:
        raise HTTPException(status_code=404, detail="Application not found.")
    return detail


@app.post("/applications/{application_id}/override")
async def override_decision(
    application_id: int,
    payload: OverrideRequest,
    _: None = Depends(verify_api_key),
):
    """Record a human credit officer review/override on a persisted decision."""
    allowed = {"APPROVE", "CONDITIONAL APPROVAL", "CONDITIONAL_APPROVAL", "REJECT"}
    norm_dec = payload.override_decision.strip().upper()
    if norm_dec not in allowed:
        raise HTTPException(status_code=400, detail=f"override_decision must be one of {sorted(allowed)}")
    if not payload.reviewer.strip() or not payload.override_reason.strip():
        raise HTTPException(status_code=400, detail="reviewer and override_reason are required.")

    updated = await run_in_threadpool(
        override_application_decision,
        application_id=application_id,
        reviewer=payload.reviewer,
        override_decision=norm_dec,
        override_reason=payload.override_reason,
    )
    if not updated:
        raise HTTPException(status_code=404, detail="Application or decision not found.")
    return updated


if __name__ == "__main__":
    import uvicorn
    uvicorn.run("main:app", host="0.0.0.0", port=8000, reload=True)
