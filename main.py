"""
FastAPI Application — Step 10
POST /analyze endpoint. Accepts PDF + company name.
Returns structured JSON or structured error. No fallback mocks.
"""
# ── Windows OpenMP conflict fix ───────────────────────────────────────────────
# PyTorch and NumPy both ship libiomp5md.dll on Windows and clash on startup.
# This must be set BEFORE any torch/numpy/transformers import.
import os
os.environ["KMP_DUPLICATE_LIB_OK"] = "TRUE"
os.environ["OMP_NUM_THREADS"] = "1"   # Prevents over-subscription on CPU
# ─────────────────────────────────────────────────────────────────────────────

import shutil
from typing import Dict, Any
from fastapi import FastAPI, File, UploadFile, Form, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from dotenv import load_dotenv

load_dotenv()

from api_interface import run_credit_analysis
from utils.logger import get_logger

logger = get_logger(__name__)

app = FastAPI(
    title="Intelli-Credit API",
    description="Production-grade AI Credit Risk Analysis Engine",
    version="2.0.0"
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:3000", "http://127.0.0.1:3000"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.get("/")
async def root():
    return {
        "name": "Intelli-Credit AI Engine",
        "version": "2.0.0",
        "status": "running",
        "docs": "http://127.0.0.1:8000/docs",
        "health": "http://127.0.0.1:8000/health",
        "analyze": "POST http://127.0.0.1:8000/analyze-company"
    }


@app.get("/health")
async def health():
    return {"status": "ok", "version": "2.0.0"}


@app.post("/analyze-company", response_model=Dict[str, Any])
async def analyze_company(
    company_name: str = Form(...),
    file: UploadFile = File(...)
):
    """
    Accepts an annual report PDF and company name.
    Returns credit risk analysis JSON or a structured error.
    """
    if file.content_type != "application/pdf":
        raise HTTPException(status_code=400, detail="Only PDF files are accepted.")

    logger.info(f"Received request for {company_name} — file: {file.filename}")

    # Use a unique temp filename to avoid Windows file-locking collisions
    import uuid
    temp_file_path = f"temp_{uuid.uuid4().hex}_{file.filename}"

    try:
        with open(temp_file_path, "wb") as buffer:
            shutil.copyfileobj(file.file, buffer)

        result = run_credit_analysis(document_path=temp_file_path, company_name=company_name)

        if result.get("status") == "failed":
            logger.error(f"Analysis failed: {result.get('error')}")
            raise HTTPException(
                status_code=422,
                detail={
                    "error": result.get("error", "Analysis failed"),
                    "missing_fields": result.get("missing_fields", [])
                }
            )

        return result

    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Unexpected error in endpoint: {e}", exc_info=True)
        raise HTTPException(status_code=500, detail=str(e))

    finally:
        # Safe cleanup — retry once if locked
        if os.path.exists(temp_file_path):
            try:
                os.remove(temp_file_path)
            except PermissionError:
                import time
                time.sleep(1)
                try:
                    os.remove(temp_file_path)
                except Exception:
                    logger.warning(f"Could not delete temp file: {temp_file_path}")


if __name__ == "__main__":
    import uvicorn
    uvicorn.run("main:app", host="0.0.0.0", port=8000, reload=True)
