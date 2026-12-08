"""Parsers for optional structured GST and Bank Statement CSV/JSON uploads."""
import csv
import io
import json
import logging
import re
from typing import Any, Dict, List, Tuple

logger = logging.getLogger(__name__)


def _to_float(val: Any) -> float:
    if val is None:
        return 0.0
    if isinstance(val, (int, float)):
        return float(val)
    cleaned = str(val).replace(",", "").replace("₹", "").strip()
    try:
        return float(cleaned)
    except ValueError:
        return 0.0


def parse_gst_bytes(raw: bytes, filename: str = "") -> Tuple[Dict[str, Any], List[Dict[str, Any]]]:
    """Parse GST return JSON or CSV bytes into (gst_summary, transactions)."""
    if not raw:
        return {}, []
    text = raw.decode("utf-8-sig", errors="replace").strip()
    if not text:
        return {}, []

    lower_name = (filename or "").lower()
    if lower_name.endswith(".json") or text.startswith(("{", "[")):
        data = json.loads(text)
        if isinstance(data, dict):
            txs = data.get("transactions") if isinstance(data.get("transactions"), list) else []
            turnover = _to_float(
                data.get("gst_turnover")
                or data.get("turnover")
                or data.get("total_sales")
                or data.get("taxable_value")
            )
            if turnover == 0 and txs:
                turnover = sum(_to_float(t.get("amount") or t.get("taxable_value") or t.get("value")) for t in txs)
            summary: Dict[str, Any] = {"gst_turnover": turnover}
            if data.get("financial_revenue") is not None:
                summary["financial_revenue"] = _to_float(data.get("financial_revenue"))
            return summary, txs
        if isinstance(data, list):
            turnover = sum(_to_float(r.get("gst_turnover") or r.get("turnover") or r.get("taxable_value") or r.get("amount")) for r in data if isinstance(r, dict))
            return {"gst_turnover": turnover}, [r for r in data if isinstance(r, dict)]

    # CSV fallback
    reader = csv.DictReader(io.StringIO(text))
    rows = list(reader)
    if not rows:
        return {}, []
    turnover = 0.0
    txs = []
    for row in rows:
        norm = {str(k).strip().lower(): v for k, v in row.items() if k is not None}
        amt = _to_float(
            norm.get("gst_turnover")
            or norm.get("turnover")
            or norm.get("taxable_value")
            or norm.get("invoice_value")
            or norm.get("amount")
            or norm.get("sales")
        )
        turnover += amt
        if norm.get("sender") or norm.get("from") or norm.get("gstin"):
            txs.append({
                "from": norm.get("from") or norm.get("sender") or norm.get("gstin"),
                "to": norm.get("to") or norm.get("receiver") or norm.get("counterparty") or norm.get("buyer_gstin"),
                "amount": amt,
            })
    return {"gst_turnover": turnover}, txs


def parse_bank_bytes(raw: bytes, filename: str = "") -> Tuple[Dict[str, Any], List[Dict[str, Any]]]:
    """Parse Bank Statement JSON or CSV bytes into (bank_summary, transactions)."""
    if not raw:
        return {}, []
    text = raw.decode("utf-8-sig", errors="replace").strip()
    if not text:
        return {}, []

    lower_name = (filename or "").lower()
    if lower_name.endswith(".json") or text.startswith(("{", "[")):
        data = json.loads(text)
        if isinstance(data, dict):
            txs = data.get("transactions") if isinstance(data.get("transactions"), list) else []
            if any(k in data for k in ("cheque_bounces", "unusual_withdrawals", "related_party_transfers", "total_credits", "emi_payments")):
                return {
                    "cheque_bounces": int(_to_float(data.get("cheque_bounces"))),
                    "unusual_withdrawals": int(_to_float(data.get("unusual_withdrawals"))),
                    "related_party_transfers": int(_to_float(data.get("related_party_transfers"))),
                    "total_credits": _to_float(data.get("total_credits") or data.get("credits")),
                    "total_debits": _to_float(data.get("total_debits") or data.get("debits")),
                    "emi_payments": int(_to_float(data.get("emi_payments"))),
                    "emi_bounces": int(_to_float(data.get("emi_bounces"))),
                    "emi_outflow_total": _to_float(data.get("emi_outflow_total")),
                }, txs
            rows = txs
        elif isinstance(data, list):
            rows = [r for r in data if isinstance(r, dict)]
        else:
            rows = []
    else:
        reader = csv.DictReader(io.StringIO(text))
        rows = [{str(k).strip().lower(): v for k, v in r.items() if k is not None} for r in reader]

    if not rows:
        return {}, []

    bounces = 0
    emi_bounces = 0
    emi_payments = 0
    emi_outflow_total = 0.0
    unusual_withdrawals = 0
    related_party = 0
    total_credits = 0.0
    total_debits = 0.0
    txs: List[Dict[str, Any]] = []

    for row in rows:
        norm = {str(k).strip().lower(): v for k, v in row.items() if k is not None}
        desc = str(norm.get("description") or norm.get("narration") or norm.get("particulars") or norm.get("remarks") or "").lower()
        debit = _to_float(norm.get("debit") or norm.get("withdrawal") or norm.get("dr"))
        credit = _to_float(norm.get("credit") or norm.get("deposit") or norm.get("cr"))
        total_debits += debit
        total_credits += credit
        is_bounce = bool(re.search(r'\b(bounce|bounced|dishonour|dishonor|return|returned|nsf|insufficient)\b', desc))
        is_emi = bool(re.search(r'\b(emi|nach|ecs|loan\s+repayment|installment|interest\s+debit)\b', desc))
        if is_bounce:
            bounces += 1
            if is_emi:
                emi_bounces += 1
        elif is_emi and debit > 0:
            emi_payments += 1
            emi_outflow_total += debit
        if re.search(r'\b(cash|atm|self)\b', desc) and debit >= 500_000:
            unusual_withdrawals += 1
        if re.search(r'\b(related\s+party|director|promoter|associate|sister\s+concern)\b', desc):
            related_party += 1
        if norm.get("from") or norm.get("sender"):
            txs.append({
                "from": norm.get("from") or norm.get("sender"),
                "to": norm.get("to") or norm.get("receiver") or norm.get("counterparty"),
                "amount": debit or credit or _to_float(norm.get("amount")),
            })

    return {
        "cheque_bounces": bounces,
        "emi_bounces": emi_bounces,
        "emi_payments": emi_payments,
        "emi_outflow_total": round(emi_outflow_total, 2),
        "unusual_withdrawals": unusual_withdrawals,
        "related_party_transfers": related_party,
        "total_credits": round(total_credits, 2),
        "total_debits": round(total_debits, 2),
    }, txs
