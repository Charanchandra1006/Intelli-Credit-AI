"""
DocumentParser — Production-grade
Steps 1–4: PDF reading → financial page detection → text prep → Gemini extraction → validation.

Key fix: filter pages more aggressively to only send those containing actual numbers,
not narrative/discursive text referencing financial statements.
"""
import os
import re
import json
import logging
from typing import Dict, Any, List, Optional

try:
    import fitz  # PyMuPDF
except ImportError:
    fitz = None

from google import genai

logger = logging.getLogger(__name__)


class FinancialExtractionError(Exception):
    def __init__(self, message: str, missing_fields: Optional[List[str]] = None):
        self.message = message
        self.missing_fields = missing_fields or []
        super().__init__(self.message)


class DocumentParser:
    # Keywords for page detection — must appear in actual table pages
    FINANCIAL_KEYWORDS = [
        "balance sheet",
        "statement of profit and loss",
        "profit and loss",
        "revenue from operations",
        "profit after tax",
        "total assets",
        "total liabilities",
        "shareholder equity",
        "shareholders equity",
        "borrowings",
        "cash flow from operations",
        "cash flow",
    ]

    # High-confidence keywords that almost always appear on actual number pages
    # (not on narrative pages that merely reference financial statements)
    TABLE_INDICATOR_KEYWORDS = [
        "revenue from operations",
        "profit before tax",
        "profit after tax",
        "total assets",
        "total liabilities",
        "net cash",
        "cash flow from operating",
        "total equity",
        "shareholders' equity",
        "total borrowings",
        "short-term borrowings",
        "long-term borrowings",
    ]

    REQUIRED_FIELDS = ["revenue", "net_profit", "total_debt", "equity", "operating_cash_flow"]

    def __init__(self):
        logger.info("Initializing DocumentParser...")
        self.api_key = os.getenv("GEMINI_API_KEY")
        self.client = None
        if self.api_key:
            try:
                self.client = genai.Client(api_key=self.api_key)
                logger.info("Gemini client initialized.")
            except Exception as e:
                logger.error(f"Gemini client init failed: {e}")
        else:
            logger.error("GEMINI_API_KEY not set.")

    # ------------------------------------------------------------------
    # STEP 1 — Detect financial pages (number-bearing pages only)
    # ------------------------------------------------------------------
    def detect_financial_pages(self, file_path: str) -> List[Dict[str, Any]]:
        logger.info(f"Scanning PDF for financial pages: {file_path}")

        if not fitz:
            raise FinancialExtractionError("PyMuPDF not installed. Run: pip install PyMuPDF")
        if not os.path.exists(file_path):
            raise FinancialExtractionError(f"File not found: {file_path}")

        all_financial_pages = []
        table_pages = []  # Higher confidence — pages with actual table rows

        try:
            with fitz.open(file_path) as doc:
                total = len(doc)
                logger.info(f"Total pages: {total}")
                print(f"[Parser] Total pages: {total}")

                for i in range(total):
                    page = doc[i]
                    text = page.get_text()
                    lower = text.lower()

                    has_keyword = any(kw in lower for kw in self.FINANCIAL_KEYWORDS)
                    has_table_kw = any(kw in lower for kw in self.TABLE_INDICATOR_KEYWORDS)

                    # Count digit sequences — pages with actual numbers have many
                    digit_sequences = len(re.findall(r'\d[\d,]+', text))

                    if has_keyword:
                        all_financial_pages.append({
                            "page_number": i + 1,
                            "text": text,
                            "has_table_kw": has_table_kw,
                            "digit_count": digit_sequences
                        })

            logger.info(f"Financial pages found: {len(all_financial_pages)}")

            # Prefer pages that have both table keywords AND lots of numbers
            # Sort by quality: table_kw presence + digit density
            all_financial_pages.sort(
                key=lambda p: (int(p["has_table_kw"]) * 1000 + p["digit_count"]),
                reverse=True
            )

            # Take the best 20 pages (those most likely to be actual tables)
            best_pages = all_financial_pages[:20]
            # Re-sort by page number for logical reading order
            best_pages.sort(key=lambda p: p["page_number"])

            print(f"[Parser] Financial pages detected: {len(all_financial_pages)}")
            print(f"[Parser] High-quality table pages selected: {len(best_pages)}")
            for p in best_pages:
                print(f"  Page {p['page_number']}: table_kw={p['has_table_kw']}, digits={p['digit_count']}")

            if not best_pages:
                raise FinancialExtractionError(
                    "Financial statements not detected in document",
                    missing_fields=self.REQUIRED_FIELDS
                )

            return best_pages

        except FinancialExtractionError:
            raise
        except Exception as e:
            raise FinancialExtractionError(f"PDF processing error: {e}")

    # ------------------------------------------------------------------
    # STEP 2 — Prepare text (minimal cleanup, preserve unit context)
    # ------------------------------------------------------------------
    def prepare_text_for_extraction(self, pages: List[Dict[str, Any]]) -> str:
        """
        Light-touch preparation:
        - Removes only pure noise symbols
        - Preserves crore/lakh/million/billion unit words
        - Hard cap at 25,000 chars
        """
        parts = []
        for p in pages:
            text = p["text"]
            for sym in ["■", "●", "•", "\x00"]:
                text = text.replace(sym, "")
            # Replace ₹ with nothing but also keep surrounding numbers intact
            text = text.replace("₹", "")
            parts.append(f"--- Page {p['page_number']} ---\n{text}")

        combined = "\n".join(parts)

        if len(combined) > 25000:
            combined = combined[:25000]

        return combined

    # ------------------------------------------------------------------
    # STEP 3 — Gemini structured extraction
    # ------------------------------------------------------------------
    def extract_financial_data(self, financial_pages: List[Dict[str, Any]]) -> Dict[str, Any]:
        if not self.client:
            raise FinancialExtractionError("Gemini client not available. Check GEMINI_API_KEY.")

        text = self.prepare_text_for_extraction(financial_pages)

        # Save debug file
        try:
            with open("debug_gemini_input.txt", "w", encoding="utf-8") as f:
                f.write(text)
            print(f"[Parser] Saved Gemini input ({len(text)} chars) → debug_gemini_input.txt")
        except Exception:
            pass

        prompt = f"""You are a financial data extraction expert specializing in Indian corporate annual reports.

Extract EXACTLY these 5 financial fields from the document text below.

CRITICAL RULES:
1. Return ONLY a raw JSON object. No markdown. No explanation. No code fences.
2. All values must be plain numbers (integers or floats). NOT strings.
3. UNIT HANDLING — Indian annual reports state amounts in Crores or Lakhs:
   - If you see a column header "(in Lakhs)", "(₹ in Lakhs)", "Amount in Lakh" → multiply each number by 100,000
   - If you see a column header "(in Crores)", "(₹ Crores)", "Amount in Crore" → multiply each number by 10,000,000
   - If numbers are already large (9+ digits), use them as-is
4. Look for these SPECIFIC line items:
   - "revenue": Look for "Revenue from Operations" or "Total Revenue" or "Turnover"
   - "net_profit": Look for "Profit for the year" or "Profit after tax" or "Net Profit"
   - "total_debt": Look for "Borrowings" (sum of non-current + current if split)
   - "equity": Look for "Total Equity" or "Shareholders' Equity" or "Net Worth"
   - "operating_cash_flow": Look for "Net cash generated from / used in Operating Activities" or "Cash from operations"
5. If a value is listed as "Nil" or "-", use 0.
6. If a field genuinely cannot be found anywhere in the text, output 0.
7. Do NOT fabricate numbers. Extract only what is written.

Required JSON format:
{{
  "revenue": <number>,
  "net_profit": <number>,
  "total_debt": <number>,
  "equity": <number>,
  "operating_cash_flow": <number>
}}

Document text:
{text}
"""

        last_error = None
        for attempt in range(3):
            try:
                import time
                if attempt > 0:
                    wait = 10 * attempt
                    logger.info(f"Retrying in {wait}s (attempt {attempt + 1}/3)...")
                    time.sleep(wait)

                logger.info(f"Gemini extraction attempt {attempt + 1}/3...")
                response = self.client.models.generate_content(
                    model="gemini-2.5-flash",
                    contents=prompt
                )
                raw = response.text.strip()
                logger.info(f"Gemini raw response: {raw[:500]}")
                print(f"[Parser] Gemini raw response: {raw[:300]}")

                # Strip markdown fences
                clean = re.sub(r"^```(?:json)?\s*", "", raw, flags=re.IGNORECASE)
                clean = re.sub(r"\s*```$", "", clean).strip()

                # Find JSON object anywhere in response
                json_match = re.search(r'\{[\s\S]*\}', clean)
                if json_match:
                    clean = json_match.group(0)

                extracted = json.loads(clean)
                logger.info(f"Extracted values: {extracted}")
                print(f"[Parser] Extracted financial data: {extracted}")
                return extracted

            except json.JSONDecodeError as e:
                last_error = f"JSON parse error: {e}"
                logger.error(f"Attempt {attempt + 1} JSON decode failed: {last_error}")
            except Exception as e:
                last_error = str(e)
                logger.error(f"Attempt {attempt + 1} Gemini call failed: {last_error}")

        raise FinancialExtractionError(
            f"Gemini failed after 3 attempts. Last error: {last_error}"
        )

    # ------------------------------------------------------------------
    # STEP 4 — Validation
    # ------------------------------------------------------------------
    def validate_financial_data(self, data: Dict[str, Any]) -> None:
        """
        Only revenue must be non-zero — it is the primary proof of extraction success.
        Total debt = 0 is valid (debt-free company).
        Equity = 0 is valid in edge cases.
        OCF can be negative (valid) or zero.
        """
        revenue = data.get("revenue", 0)
        if not revenue or revenue == 0:
            raise FinancialExtractionError(
                "Financial extraction failed — revenue is zero or missing. "
                "The document may not contain extractable financial statements.",
                missing_fields=["revenue"]
            )
        logger.info(f"Validation passed: revenue={revenue}")

    # ------------------------------------------------------------------
    # RAG chunking
    # ------------------------------------------------------------------
    def extract_document_chunks(self, file_path: str, chunk_token_size: int = 1000) -> List[Dict[str, Any]]:
        logger.info(f"Chunking document: {file_path}")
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
            logger.info(f"Chunks generated: {len(chunks)}")
            print(f"[Parser] Chunks generated: {len(chunks)}")
            return chunks
        except Exception as e:
            logger.warning(f"Chunking failed: {e}")
            return []
