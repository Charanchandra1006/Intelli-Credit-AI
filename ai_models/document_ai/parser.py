"""
DocumentParser — Production-grade
Steps 1–4: full PDF scan → financial page detection → pdfplumber table extraction → 
           Gemini JSON extraction → debt computation → validation.

Debt extraction logic:
 1. Tries direct Gemini extraction from Balance Sheet text
 2. Explicitly searches for Lt/St borrowings line items
 3. Computes total_debt = LT borrowings + ST borrowings + CP-LTD + lease liabilities
 4. Never silently returns Nil if borrowings text is present
"""
import os
import re
import json
import logging
import time
from typing import Dict, Any, List, Optional

try:
    import fitz  # PyMuPDF
except ImportError:
    fitz = None

try:
    import pdfplumber
except ImportError:
    pdfplumber = None

from google import genai
from google.genai import types

logger = logging.getLogger(__name__)


class FinancialExtractionError(Exception):
    def __init__(self, message: str, missing_fields: Optional[List[str]] = None):
        self.message = message
        self.missing_fields = missing_fields or []
        super().__init__(self.message)


# Keywords for financial page detection
FINANCIAL_KEYWORDS = [
    "balance sheet", "statement of profit and loss", "profit and loss",
    "revenue from operations", "profit after tax", "total assets",
    "total liabilities", "shareholder equity", "shareholders equity",
    "borrowings", "cash flow from operations", "cash flow",
]

# Keywords that strongly indicate the actual Balance Sheet table (not narrative)
TABLE_INDICATOR_KEYWORDS = [
    "revenue from operations", "profit before tax", "profit after tax",
    "total assets", "total liabilities", "net cash", "cash flow from operating",
    "total equity", "shareholders' equity", "total borrowings",
    "short-term borrowings", "long-term borrowings", "non-current liabilities",
]

# Keywords for Balance Sheet specific pages
BALANCE_SHEET_KEYWORDS = [
    "balance sheet", "statement of financial position",
    "total borrowings", "long term borrowings", "long-term borrowings",
    "short term borrowings", "short-term borrowings",
    "non-current liabilities", "current liabilities",
]

REQUIRED_FIELDS = ["revenue", "net_profit", "total_debt", "equity", "operating_cash_flow"]


class DocumentParser:
    def __init__(self):
        logger.info("Initializing DocumentParser...")
        self.api_key = os.getenv("GEMINI_API_KEY")
        self.client = None
        if self.api_key:
            try:
                self.client = genai.Client(
                    api_key=self.api_key,
                    http_options=types.HttpOptions(timeout=60_000),
                )
                logger.info("Gemini client initialized (60s HTTP timeout).")
            except Exception as e:
                logger.error(f"Gemini client init failed: {e}")
        else:
            logger.error("GEMINI_API_KEY not set.")

    # ------------------------------------------------------------------
    # STEP 1 — Score and select best financial pages
    # ------------------------------------------------------------------
    def detect_financial_pages(self, file_path: str) -> List[Dict[str, Any]]:
        logger.info(f"Scanning PDF: {file_path}")
        if not fitz:
            raise FinancialExtractionError("PyMuPDF not installed.")
        if not os.path.exists(file_path):
            raise FinancialExtractionError(f"File not found: {file_path}")

        all_pages = []
        try:
            with fitz.open(file_path) as doc:
                total = len(doc)
                logger.info(f"Total pages: {total}")
                print(f"[Parser] Total pages: {total}")

                # Scan ALL pages — financial statements can appear on any page
                total_chars = 0
                for i in range(total):
                    text = doc[i].get_text()
                    total_chars += len(text.strip())
                    lower = text.lower()
                    has_kw = any(kw in lower for kw in FINANCIAL_KEYWORDS)
                    has_table_kw = any(kw in lower for kw in TABLE_INDICATOR_KEYWORDS)
                    has_bs_kw = any(kw in lower for kw in BALANCE_SHEET_KEYWORDS)
                    digit_count = len(re.findall(r'\d[\d,]+', text))

                    if has_kw:
                        all_pages.append({
                            "page_number": i + 1,
                            "text": text,
                            "has_table_kw": has_table_kw,
                            "has_bs_kw": has_bs_kw,
                            "digit_count": digit_count,
                        })

                # Scanned-PDF OCR fallback only when PyMuPDF text is virtually empty
                if not all_pages and total > 0 and (total_chars / total) < 40:
                    try:
                        from ai_models.ocr_engine.doctr_ocr import OCREngine
                        ocr = OCREngine()
                        if ocr.enabled:
                            logger.info("Scanned PDF detected — running DocTR OCR fallback...")
                            ocr_text = ocr.extract_text(file_path)
                            if ocr_text.strip():
                                for idx, page_chunk in enumerate(ocr_text.split("\f")):
                                    lo = page_chunk.lower()
                                    if any(kw in lo for kw in FINANCIAL_KEYWORDS):
                                        all_pages.append({
                                            "page_number": idx + 1,
                                            "text": page_chunk,
                                            "has_table_kw": any(kw in lo for kw in TABLE_INDICATOR_KEYWORDS),
                                            "has_bs_kw": any(kw in lo for kw in BALANCE_SHEET_KEYWORDS),
                                            "digit_count": len(re.findall(r'\d[\d,]+', page_chunk)),
                                        })
                    except Exception as ocr_err:
                        logger.warning(f"OCR fallback skipped: {ocr_err}")

        except FinancialExtractionError:
            raise
        except Exception as e:
            raise FinancialExtractionError(f"PDF processing error: {e}")

        logger.info(f"Financial pages found: {len(all_pages)}")
        print(f"[Parser] Financial pages detected: {len(all_pages)}")

        if not all_pages:
            raise FinancialExtractionError(
                "Financial statements not detected in document",
                missing_fields=REQUIRED_FIELDS
            )

        # ── Bucket pages by statement type ─────────────────────────────────────
        # A single score filled all 20 slots with BS pages, missing P&L entirely.
        # Solution: select independently from P&L, BS, and Cash Flow buckets.
        PL_KWS = [
            "revenue from operations", "profit before tax", "profit after tax",
            "profit for the year", "total revenue", "total income",
            "statement of profit", "profit and loss",
        ]
        BS_KWS_LOCAL = [
            "balance sheet", "total assets", "total equity",
            "non-current liabilities", "total borrowings",
            "long-term borrowings", "short-term borrowings",
        ]
        CF_KWS = [
            "cash flow from operating", "net cash from operating",
            "cash flow statement", "cash generated from operations",
        ]

        pl_pages, bs_pages, cf_pages, other_pages = [], [], [], []
        for p in all_pages:
            lo = p["text"].lower()
            if any(kw in lo for kw in PL_KWS):
                p["type"] = "PL"
                pl_pages.append(p)
            elif any(kw in lo for kw in CF_KWS):
                p["type"] = "CF"
                cf_pages.append(p)
            elif any(kw in lo for kw in BS_KWS_LOCAL):
                p["type"] = "BS"
                bs_pages.append(p)
            else:
                p["type"] = "other"
                other_pages.append(p)

        for bucket in [pl_pages, bs_pages, cf_pages, other_pages]:
            bucket.sort(key=lambda p: p["digit_count"], reverse=True)

        # 8 P&L + 8 BS + 4 CF = 20 pages covering all required fields
        selected = pl_pages[:8] + bs_pages[:8] + cf_pages[:4]
        if len(selected) < 10:
            selected += other_pages[:20 - len(selected)]
        selected = selected[:20]
        selected.sort(key=lambda p: p["page_number"])

        print(
            f"[Parser] Pages selected: {len(selected)} "
            f"(P&L={len(pl_pages[:8])}, BS={len(bs_pages[:8])}, CF={len(cf_pages[:4])})"
        )
        for p in selected:
            print(f"  Page {p['page_number']}: type={p['type']}, digits={p['digit_count']}")

        return selected

    # ------------------------------------------------------------------
    # STEP 2 — pdfplumber table extraction for debt components
    # ------------------------------------------------------------------
    @staticmethod
    def _detect_unit_multiplier(page_text: str) -> float:
        """Detect Indian/standard reporting unit multiplier from page text."""
        lo = page_text.lower()
        if re.search(r'\b(crores?|cr\.?)\b', lo):
            return 10_000_000.0
        if re.search(r'\b(lakhs?|lacs?)\b', lo):
            return 100_000.0
        if re.search(r'\bmillions?\b', lo):
            return 1_000_000.0
        if re.search(r'\bthousands?\b', lo):
            return 1_000.0
        return 1.0

    @staticmethod
    def _extract_current_year_value(row: List[Any], note_col_idx: Optional[int] = None) -> Optional[float]:
        """
        Extract the current-year numeric cell from a balance sheet table row,
        skipping Note reference numbers (small integers before formatted numbers).
        """
        candidates = []
        for idx, cell in enumerate(row):
            if idx == 0 or idx == note_col_idx or not cell:
                continue
            raw = str(cell).replace("\n", " ").strip()
            # Handle accounting negative parentheses e.g. (1,234.50)
            neg = raw.startswith("(") and raw.endswith(")")
            cleaned = raw.strip("()").replace(",", "").replace(" ", "")
            # Ignore pure note-like tokens like "16A" or "-" or "Nil"
            if not cleaned or cleaned in {"-", "–", "—", "nil", "na"}:
                continue
            try:
                val = float(cleaned)
                if neg:
                    val = -val
                candidates.append((idx, raw, val))
            except ValueError:
                continue

        if not candidates:
            return None

        # If the first numeric candidate looks like an unformatted Note ref (< 200,
        # no decimal point, no comma) and a subsequent column is larger or formatted, skip it.
        if len(candidates) >= 2:
            _, first_raw, first_val = candidates[0]
            _, second_raw, second_val = candidates[1]
            looks_like_note = (
                0 < first_val < 200
                and "." not in first_raw
                and "," not in first_raw
                and ("," in second_raw or "." in second_raw or abs(second_val) >= 200)
            )
            if looks_like_note:
                return candidates[1][2]

        return candidates[0][2]

    def extract_borrowings_from_tables(self, file_path: str, page_numbers: List[int]) -> Dict[str, Any]:
        """
        Uses pdfplumber to extract structured table data from Balance Sheet pages.
        Looks for borrowings/debt line items, skips Note columns, applies unit scaling,
        and avoids double-counting total rows against component rows.
        """
        if not pdfplumber:
            logger.warning("pdfplumber not installed. Skipping table-based debt extraction.")
            return {}

        COMPONENT_PATTERNS = [
            r"long[\s\-]*term\s+borrowings?",
            r"non[\s\-]*current\s+borrowings?",
            r"short[\s\-]*term\s+borrowings?",
            r"current\s+borrowings?",
            r"current\s+portion\s+of\s+long[\s\-]*term",
            r"current\s+maturities\s+of\s+long[\s\-]*term",
            r"lease\s+liabilities",
            r"debt\s+securities",
            r"subordinated\s+liabilities",
        ]
        TOTAL_PATTERN = r"total\s+(?:borrowings?|debt)"

        debt_components = []
        total_rows = []

        try:
            with pdfplumber.open(file_path) as pdf:
                for page_num in page_numbers:
                    if page_num > len(pdf.pages):
                        continue
                    page = pdf.pages[page_num - 1]
                    page_text = page.extract_text() or ""
                    multiplier = self._detect_unit_multiplier(page_text)
                    tables = page.extract_tables() or []

                    for table in tables:
                        if not table:
                            continue
                        # Detect explicit "Note" column from header rows
                        note_col_idx = None
                        for header_row in table[:3]:
                            if not header_row:
                                continue
                            for idx, cell in enumerate(header_row):
                                if cell and re.search(r'\bnotes?\b', str(cell), re.IGNORECASE):
                                    note_col_idx = idx
                                    break
                            if note_col_idx is not None:
                                break

                        for row in table:
                            if not row:
                                continue
                            row_text = " ".join([str(c).lower() for c in row if c])
                            if re.search(TOTAL_PATTERN, row_text, re.IGNORECASE):
                                val = self._extract_current_year_value(row, note_col_idx)
                                if val is not None and val > 0:
                                    scaled = val * (multiplier if val < 1e7 else 1.0)
                                    total_rows.append({"label": row_text[:80], "value": scaled})
                                continue

                            for pattern in COMPONENT_PATTERNS:
                                if re.search(pattern, row_text, re.IGNORECASE):
                                    val = self._extract_current_year_value(row, note_col_idx)
                                    if val is not None and val > 0:
                                        scaled = val * (multiplier if val < 1e7 else 1.0)
                                        debt_components.append({"label": row_text[:80], "value": scaled})
                                        logger.info(f"Borrowings detected: {row_text[:60]} -> {scaled:,.0f}")
                                    break

        except Exception as e:
            logger.warning(f"pdfplumber table extraction error: {e}")
            return {}

        if total_rows:
            # Prefer explicit Total Borrowings row to avoid double-counting sub-items
            total = max(r["value"] for r in total_rows)
            logger.info(f"Computed total debt from total row: {total:,.0f}")
            return {"debt_components": total_rows, "total_debt_computed": total}

        if not debt_components:
            return {}

        total = sum(d["value"] for d in debt_components)
        logger.info(f"Computed total debt: {total:,.0f} from {len(debt_components)} components")
        return {"debt_components": debt_components, "total_debt_computed": total}

    # ------------------------------------------------------------------
    # STEP 3 — Prepare text (minimal cleanup, preserve unit context)
    # ------------------------------------------------------------------
    def prepare_text_for_extraction(self, pages: List[Dict[str, Any]]) -> str:
        parts = []
        for p in pages:
            text = p["text"]
            for sym in ["■", "●", "•", "\x00"]:
                text = text.replace(sym, "")
            text = text.replace("₹", "").replace("`", "")
            parts.append(f"--- Page {p['page_number']} ---\n{text}")

        combined = "\n".join(parts)
        if len(combined) > 25000:
            combined = combined[:25000]
        return combined

    # ------------------------------------------------------------------
    # STEP 4 — Gemini structured extraction
    # ------------------------------------------------------------------
    def extract_financial_data(self, financial_pages: List[Dict[str, Any]],
                               file_path: str = None) -> Dict[str, Any]:
        if not self.client:
            raise FinancialExtractionError("Gemini client not available. Check GEMINI_API_KEY.")

        text = self.prepare_text_for_extraction(financial_pages)
        logger.debug(f"Prepared Gemini input ({len(text)} chars)")

        # Run pdfplumber debt extraction if file_path provided
        pdfplumber_debt = {}
        if file_path:
            bs_page_numbers = [
                p["page_number"] for p in financial_pages if p.get("has_bs_kw")
            ]
            pdfplumber_debt = self.extract_borrowings_from_tables(file_path, bs_page_numbers)

        prompt = f"""You are a financial data extraction expert specializing in Indian corporate annual reports.

Extract these financial fields from the document text. Return ONLY a raw JSON object.

CRITICAL RULES:
1. Return ONLY a raw JSON object. No markdown. No code fences. No explanation.
2. All values must be plain numbers (floats). NOT strings.
3. UNIT HANDLING — CRITICAL:
   - If page header says "(in Lakhs)" or "Rs. in Lakh" → multiply extracted number by 100,000
   - If page header says "(in Crores)" or "Rs. in Crore" → multiply extracted number by 10,000,000
   - If page header says "(in Millions)" → multiply extracted number by 1,000,000
   - Example: if header = "(in Lakh)" and value shown = 4949 → output 494900000
   - If numbers are already 9+ digits, use as-is
4. REQUIRED FIELDS (current year, i.e. the FIRST/LEFT data column after labels):
   - "revenue": Revenue from Operations or Total Revenue or Turnover
   - "net_profit": Profit for the year / Profit after tax / PAT
   - "total_debt": SUM of Long-Term Borrowings + Short-Term Borrowings + Debt Securities + Lease Liabilities + Current Maturities of LT Debt. If ALL borrowing lines show Nil/0/-, output 0.
   - "equity": Total Equity or Shareholders Equity or Total Net Worth
   - "operating_cash_flow": Net Cash from Operating Activities (from Cash Flow Statement)
5. EXTENDED FIELDS (extract if present in P&L / Balance Sheet, otherwise output 0):
   - "pbt": Profit Before Tax
   - "depreciation": Depreciation and Amortization Expense
   - "interest_expense": Finance Costs / Interest Expense
   - "ebitda": EBITDA or Operating Profit before Depreciation & Finance Costs (or PBT + Finance Costs + Depreciation)
   - "total_assets": Total Assets
   - "total_liabilities": Total Liabilities = Total Non-Current Liabilities + Total Current Liabilities (or Total Equity & Liabilities MINUS Total Equity; NEVER output Non-Current Liabilities alone)
   - "current_assets": Total Current Assets (if classified BS; else 0)
   - "current_liabilities": Total Current Liabilities (if classified BS; else 0)
   - "inventory": Inventories (if disclosed; else 0)
6. MULTI-YEAR: If the document has prior year columns, ALSO extract:
   - "revenue_prior_year": prior year Revenue from Operations (for growth calculation)
   - "net_profit_prior_year": prior year PAT
   If prior year not available, omit these fields.
7. If a field is genuinely absent from the document, output 0.

Required JSON:
{{
  "revenue": <number>,
  "net_profit": <number>,
  "total_debt": <number>,
  "equity": <number>,
  "operating_cash_flow": <number>,
  "pbt": <number>,
  "depreciation": <number>,
  "interest_expense": <number>,
  "ebitda": <number>,
  "total_assets": <number>,
  "total_liabilities": <number>,
  "current_assets": <number>,
  "current_liabilities": <number>,
  "inventory": <number>,
  "revenue_prior_year": <number or omit>,
  "net_profit_prior_year": <number or omit>
}}

Document text:
{text}
"""

        # Model fallback chain — each model has its own separate daily quota.
        # On 429 RESOURCE_EXHAUSTED, switch to next model immediately.
        GEMINI_MODELS = [
            "gemini-2.5-flash",
            "gemini-2.0-flash",
            "gemini-flash-latest",
        ]

        last_error = None
        sanity_feedback = ""

        for model_name in GEMINI_MODELS:
            logger.info(f"[Parser] Trying model: {model_name}")
            print(f"[Parser] Trying Gemini model: {model_name}")

            for attempt in range(2):   # 2 attempts per model, then move to next
                try:
                    if attempt > 0:
                        time.sleep(2)

                    effective_prompt = prompt if not sanity_feedback else f"{prompt}\n\nCORRECTION NOTE: {sanity_feedback}"
                    response = self.client.models.generate_content(
                        model=model_name,
                        contents=effective_prompt,
                        config=types.GenerateContentConfig(
                            temperature=0.0,
                            response_mime_type="application/json",
                        ),
                    )
                    raw = response.text.strip()
                    logger.info(f"Gemini [{model_name}] raw response: {raw[:300]}")
                    print(f"[Parser] Gemini [{model_name}] response: {raw[:300]}")

                    clean = re.sub(r"^```(?:json)?\s*", "", raw, flags=re.IGNORECASE)
                    clean = re.sub(r"\s*```$", "", clean).strip()
                    json_match = re.search(r'\{[\s\S]*\}', clean)
                    if json_match:
                        clean = json_match.group(0)

                    extracted = json.loads(clean)

                    # Derive EBITDA deterministically from PBT + Interest + Depreciation if omitted
                    if float(extracted.get("ebitda") or 0) == 0:
                        pbt = float(extracted.get("pbt") or 0)
                        dep = float(extracted.get("depreciation") or 0)
                        intr = float(extracted.get("interest_expense") or 0)
                        if pbt != 0 or dep != 0:
                            extracted["ebitda"] = pbt + intr + dep

                    sanity_issue = self._check_extraction_sanity(extracted)
                    if sanity_issue and attempt == 0:
                        logger.warning(f"[{model_name}] Sanity check failed ({sanity_issue}); retrying once...")
                        sanity_feedback = sanity_issue
                        continue

                    # Override total_debt with pdfplumber ONLY when Gemini returned 0
                    gemini_debt = float(extracted.get("total_debt") or 0)
                    plumber_debt = float(pdfplumber_debt.get("total_debt_computed") or 0)

                    if gemini_debt == 0 and plumber_debt > 0:
                        logger.info(f"Overriding Gemini debt=0 with pdfplumber debt={plumber_debt}")
                        extracted["total_debt"] = plumber_debt
                    elif plumber_debt > 0 and abs(plumber_debt - gemini_debt) / max(gemini_debt, 1) > 0.3:
                        logger.warning(
                            f"Debt discrepancy note: Gemini={gemini_debt:,.0f}, pdfplumber={plumber_debt:,.0f}. Keeping Gemini value."
                        )

                    logger.info(f"Final extracted values [{model_name}]: {extracted}")
                    print(f"[Parser] Extracted financial data: {extracted}")
                    return extracted   # ← SUCCESS

                except json.JSONDecodeError as e:
                    last_error = f"JSON parse error: {e}"
                    logger.error(f"[{model_name}] attempt {attempt+1} JSON parse failed: {last_error}")
                    break  # JSON error means the model responded but output was bad — skip to next model

                except Exception as e:
                    err_str = str(e)
                    last_error = err_str

                    if any(code in err_str for code in ("401", "403", "404")):
                        logger.error(f"[{model_name}] non-retryable error: {err_str[:200]}")
                        break

                    # 429 = quota exhausted for THIS model — skip to next model immediately
                    if "429" in err_str or "RESOURCE_EXHAUSTED" in err_str:
                        delay_match = re.search(r"retryDelay.*?'(\d+)s'", err_str)
                        retry_secs = min(int(delay_match.group(1)) if delay_match else 5, 5)
                        logger.warning(
                            f"[{model_name}] 429 quota exhausted — "
                            f"switching to next model in {retry_secs}s"
                        )
                        print(f"[Parser] {model_name} quota exhausted. Switching model in {retry_secs}s...")
                        time.sleep(retry_secs)
                        break  # skip remaining attempts on this model

                    logger.error(f"[{model_name}] attempt {attempt+1} failed: {err_str[:200]}")

        raise FinancialExtractionError(
            f"All Gemini models exhausted. Last error: {last_error}"
        )

    @staticmethod
    def _check_extraction_sanity(data: Dict[str, Any]) -> str:
        """Check accounting balance and EBITDA plausibility; return issue string or empty."""
        rev = float(data.get("revenue") or 0)
        ebitda = float(data.get("ebitda") or 0)
        assets = float(data.get("total_assets") or 0)
        liab = float(data.get("total_liabilities") or 0)
        debt = float(data.get("total_debt") or 0)
        equity = float(data.get("equity") or 0)

        if rev > 0 and abs(ebitda) > rev * 1.5:
            return (
                f"EBITDA ({ebitda:,.0f}) exceeds 1.5x Revenue ({rev:,.0f}); "
                "re-check units and current-year column."
            )
        if (assets > 0 and debt > assets * 1.1) or (liab > 0 and debt > liab * 1.25):
            return (
                f"Extracted total_debt ({debt:,.0f}) exceeds total_assets ({assets:,.0f}) / "
                f"total_liabilities ({liab:,.0f}); verify decimal placement and units."
            )
        if assets > 0 and liab > 0 and equity != 0:
            rhs = liab + equity
            if abs(assets - rhs) / assets > 0.25:
                return (
                    f"Balance sheet check failed: total_assets ({assets:,.0f}) != "
                    f"total_liabilities + equity ({rhs:,.0f}). Verify units and columns."
                )
        return ""


    # ------------------------------------------------------------------
    # STEP 5 — Validation (only revenue must be non-zero)
    # ------------------------------------------------------------------
    def validate_financial_data(self, data: Dict[str, Any]) -> None:
        revenue = data.get("revenue", 0)
        if not revenue or revenue == 0:
            raise FinancialExtractionError(
                "Financial extraction failed — revenue is zero or missing. "
                "The document may not contain extractable financial statements.",
                missing_fields=["revenue"]
            )

        # ── Revenue magnitude sanity check ──────────────────────────────────
        # Units: Indian annual reports range from ₹1 Lakh to ₹10 Lakh Crore
        # If revenue < ₹1 Lakh (100,000) it is almost certainly a unit error
        # (Gemini returned the raw Lakh figure instead of absolute rupees)
        if 0 < revenue < 100_000:
            logger.warning(
                f"Revenue {revenue} looks too small (Lakh unit error?). "
                f"Applying 100,000x correction: {revenue * 100_000}"
            )
            data["revenue"] = revenue * 100_000
            for field in [
                "net_profit", "total_debt", "equity", "operating_cash_flow",
                "pbt", "depreciation", "ebitda", "interest_expense",
                "total_assets", "total_liabilities", "current_assets", "current_liabilities",
                "inventory", "revenue_prior_year", "net_profit_prior_year",
            ]:
                v = data.get(field)
                if isinstance(v, (int, float)) and v != 0:
                    data[field] = v * 100_000
            logger.info(f"Corrected values: {data}")

        # Ind-AS Schedule III fix: if non-current liabilities alone was put in total_liabilities
        # (< current_liabilities), combine non-current + current when closer to Total Assets - Equity.
        assets = float(data.get("total_assets") or 0)
        liab = float(data.get("total_liabilities") or 0)
        curr_liab = float(data.get("current_liabilities") or 0)
        eq = float(data.get("equity") or 0)
        if assets > 0 and eq > 0 and curr_liab > 0 and 0 < liab < curr_liab:
            combined = liab + curr_liab
            if abs(assets - (combined + eq)) < abs(assets - (liab + eq)):
                logger.warning(
                    f"total_liabilities ({liab:,.0f}) < current_liabilities ({curr_liab:,.0f}); "
                    f"combining non-current + current = {combined:,.0f}."
                )
                data["total_liabilities"] = combined

        debt = data.get("total_debt", 0)
        if debt == 0:
            print("[Parser] total_debt = 0 (debt-free or no borrowings found in document)")
        else:
            print(f"[Parser] total_debt = {debt} (extracted successfully)")
        logger.info(f"Validation passed. revenue={data.get('revenue')}, total_debt={debt}")

    # ------------------------------------------------------------------
    # RAG chunking
    # ------------------------------------------------------------------
    def extract_document_chunks(self, file_path: str, chunk_token_size: int = 1000) -> List[Dict[str, Any]]:
        chunks = []
        if not fitz or not os.path.exists(file_path):
            logger.warning("PyMuPDF unavailable or file not found.")
            return []
        try:
            with fitz.open(file_path) as doc:
                total = len(doc)
                print(f"[Parser] Chunking {total} pages...")
                for i in range(total):
                    words = doc[i].get_text().split()
                    for j in range(0, len(words), chunk_token_size):
                        chunk = " ".join(words[j:j + chunk_token_size])
                        if chunk.strip():
                            chunks.append({"chunk_text": chunk, "page_number": i + 1})
            print(f"[Parser] Chunks generated: {len(chunks)}")
            return chunks
        except Exception as e:
            logger.warning(f"Chunking failed: {e}")
            return []
