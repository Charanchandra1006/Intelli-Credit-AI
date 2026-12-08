"""Repository helpers for persisting credit applications, documents, findings, sources, and decisions."""
import hashlib
import json
import os
import re
import shutil
from datetime import datetime, timezone
from typing import Any, Dict, List, Optional

from sqlalchemy import func

from db.database import get_db, init_db
from db.models import (
    Application,
    Company,
    Decision,
    Document,
    Financial,
    Finding,
    Person,
    Relationship,
    Source,
)

UPLOAD_STORE_DIR = os.path.join(os.path.dirname(os.path.dirname(__file__)), "data", "uploads")


def _sha256_file(path: str) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1024 * 1024), b""):
            h.update(chunk)
    return h.hexdigest()


def _sha256_text(text: str) -> str:
    return hashlib.sha256((text or "").encode("utf-8")).hexdigest()


def _safe_filename(name: str) -> str:
    base = os.path.basename(name or "upload.pdf")
    return re.sub(r"[^A-Za-z0-9._-]", "_", base) or "upload.pdf"


def _archive_file(src_path: str, filename: str, sha256: str) -> str:
    os.makedirs(UPLOAD_STORE_DIR, exist_ok=True)
    dest = os.path.join(UPLOAD_STORE_DIR, f"{sha256[:16]}_{_safe_filename(filename)}")
    if not os.path.exists(dest):
        shutil.copy2(src_path, dest)
    return dest


def _get_or_create_company(db, name: str, profile: Optional[Dict[str, Any]] = None) -> Company:
    prof = profile or {}
    cin = (prof.get("cin") or "").strip() or None
    company = None
    if cin:
        company = db.query(Company).filter(Company.cin == cin).first()
    if not company:
        company = (
            db.query(Company)
            .filter(func.lower(Company.name) == name.strip().lower())
            .first()
        )
    if company:
        if cin and not company.cin:
            company.cin = cin
        if prof.get("pan") and not company.pan:
            company.pan = prof["pan"]
        if prof.get("gstin") and not company.gstin:
            company.gstin = prof["gstin"]
        if prof.get("industry") and prof["industry"] != "Unknown":
            company.industry = prof["industry"]
        if prof.get("headquarters") and prof["headquarters"] != "Unknown":
            company.headquarters = prof["headquarters"]
        if prof.get("year_of_incorporation"):
            company.year_of_incorporation = prof["year_of_incorporation"]
        return company

    company = Company(
        name=name.strip(),
        cin=cin,
        pan=(prof.get("pan") or "").strip() or None,
        gstin=(prof.get("gstin") or "").strip() or None,
        industry=prof.get("industry") if prof.get("industry") != "Unknown" else None,
        headquarters=prof.get("headquarters") if prof.get("headquarters") != "Unknown" else None,
        year_of_incorporation=prof.get("year_of_incorporation"),
    )
    db.add(company)
    db.flush()
    return company


def persist_analysis_run(
    request_id: str,
    company_name: str,
    mode: str,
    pdf_path: str,
    pdf_filename: str,
    result: Dict[str, Any],
    caf_data: Optional[Dict[str, Any]] = None,
    extra_docs: Optional[List[Dict[str, Any]]] = None,
) -> Dict[str, int]:
    """Persist company, application, document, financials, findings, sources, and decision."""
    init_db()
    with get_db() as db:
        er = result.get("entity_resolution") or {}
        profile = dict(result.get("company_profile") or {})
        for k in ("cin", "pan", "gstin", "industry", "year_of_incorporation"):
            if er.get(k) and not profile.get(k):
                profile[k] = er[k]
        if er.get("registered_office") and not profile.get("headquarters"):
            profile["headquarters"] = er["registered_office"]
        company = _get_or_create_company(db, company_name, profile=profile)

        existing_app = db.query(Application).filter(Application.request_id == request_id).first()
        if existing_app:
            app_row = existing_app
            app_row.status = "complete"
            app_row.caf_json = json.dumps(caf_data) if caf_data else None
        else:
            app_row = Application(
                request_id=request_id,
                company_id=company.id,
                mode=mode,
                caf_json=json.dumps(caf_data) if caf_data else None,
                status="complete",
            )
            db.add(app_row)
            db.flush()

        # Archive primary PDF + create Document & Source rows
        doc_row = None
        pdf_source = None
        if pdf_path and os.path.exists(pdf_path):
            pdf_hash = _sha256_file(pdf_path)
            archived_path = _archive_file(pdf_path, pdf_filename, pdf_hash)
            doc_row = Document(
                application_id=app_row.id,
                company_id=company.id,
                type="annual_report",
                fy="current",
                filename=_safe_filename(pdf_filename),
                file_path=archived_path,
                sha256=pdf_hash,
            )
            db.add(doc_row)
            db.flush()

            pdf_source = Source(
                url=f"file://{archived_path}",
                title=_safe_filename(pdf_filename),
                published_at=None,
                snapshot_path=archived_path,
                hash=pdf_hash,
            )
            db.add(pdf_source)
            db.flush()

        # Store optional extra structured files (GST / bank CSV/JSON) metadata
        for extra in extra_docs or []:
            raw_bytes = extra.get("bytes") or b""
            ext_hash = hashlib.sha256(raw_bytes).hexdigest()
            os.makedirs(UPLOAD_STORE_DIR, exist_ok=True)
            ext_name = _safe_filename(extra.get("filename") or f"{extra.get('type', 'doc')}.dat")
            ext_path = os.path.join(UPLOAD_STORE_DIR, f"{ext_hash[:16]}_{ext_name}")
            if raw_bytes and not os.path.exists(ext_path):
                with open(ext_path, "wb") as f:
                    f.write(raw_bytes)
            db.add(Document(
                application_id=app_row.id,
                company_id=company.id,
                type=extra.get("type") or "structured",
                fy="current",
                filename=ext_name,
                file_path=ext_path,
                sha256=ext_hash,
            ))

        # Store extracted financial fields
        fin_data = result.get("financial_data") or {}
        for field_name, val in fin_data.items():
            if isinstance(val, (int, float)):
                fy_label = "prior_year" if field_name.endswith("_prior_year") else "current"
                db.add(Financial(
                    application_id=app_row.id,
                    company_id=company.id,
                    fy=fy_label,
                    field=field_name,
                    value=float(val),
                    page_ref=None,
                    doc_id=doc_row.id if doc_row else None,
                ))

        # Store management/directors as Person + Relationship rows (with DIN when resolved)
        person_by_key: Dict[str, Person] = {}
        directors_src = er.get("directors") or result.get("management") or []
        for member in directors_src:
            m_name = (member.get("name") or "").strip()
            if not m_name:
                continue
            m_din = member.get("din")
            person = None
            if m_din:
                person = db.query(Person).filter(Person.din == m_din).first()
            if not person:
                person = db.query(Person).filter(func.lower(Person.name) == m_name.lower()).first()
            if not person:
                person = Person(name=m_name, din=m_din)
                db.add(person)
                db.flush()
            elif m_din and not person.din:
                person.din = m_din
            person_by_key[m_name.lower()] = person
            if m_din:
                person_by_key[str(m_din)] = person
            db.add(Relationship(
                from_type="person",
                from_id=person.id,
                to_type="company",
                to_id=company.id,
                type="director_of",
                designation=member.get("designation"),
                source_id=pdf_source.id if pdf_source else None,
            ))

        # Store Promoters
        for prom in er.get("promoters") or []:
            p_name = (prom.get("name") or "").strip()
            if not p_name:
                continue
            p_id_val = prom.get("din_or_cin")
            if prom.get("type") == "individual":
                p_row = db.query(Person).filter(func.lower(Person.name) == p_name.lower()).first()
                if not p_row:
                    p_row = Person(name=p_name, din=p_id_val if p_id_val and len(p_id_val) == 8 else None)
                    db.add(p_row)
                    db.flush()
                from_t, from_i = "person", p_row.id
            else:
                c_row = _get_or_create_company(db, p_name, profile={"cin": p_id_val if p_id_val and len(p_id_val) == 21 else None})
                from_t, from_i = "company", c_row.id
            db.add(Relationship(
                from_type=from_t,
                from_id=from_i,
                to_type="company",
                to_id=company.id,
                type="promoter_of",
                source_id=pdf_source.id if pdf_source else None,
            ))

        # Store Subsidiaries
        for sub in er.get("subsidiaries") or []:
            s_name = (sub.get("name") or "").strip()
            if not s_name:
                continue
            sub_co = _get_or_create_company(db, s_name, profile={"cin": sub.get("cin")})
            db.add(Relationship(
                from_type="company",
                from_id=sub_co.id,
                to_type="company",
                to_id=company.id,
                type=sub.get("relationship") or "subsidiary_of",
                source_id=pdf_source.id if pdf_source else None,
            ))

        # Store Statutory Auditors
        for aud in er.get("auditors") or []:
            a_name = (aud.get("name") or "").strip()
            if not a_name:
                continue
            aud_co = _get_or_create_company(db, a_name, profile={})
            db.add(Relationship(
                from_type="company",
                from_id=aud_co.id,
                to_type="company",
                to_id=company.id,
                type="auditor_of",
                designation=aud.get("firm_reg_no"),
                source_id=pdf_source.id if pdf_source else None,
            ))

        # Store Findings traced to Sources
        pdf_src_id = pdf_source.id if pdf_source else None
        for flag in result.get("fraud_flags") or []:
            db.add(Finding(
                application_id=app_row.id,
                entity_type="company",
                entity_id=company.id,
                category="fraud",
                claim=str(flag),
                severity=str(result.get("fraud_risk") or "MEDIUM").upper(),
                confidence=0.85,
                source_id=pdf_src_id,
            ))

        for sig in result.get("early_warning_signals") or []:
            db.add(Finding(
                application_id=app_row.id,
                entity_type="company",
                entity_id=company.id,
                category="early_warning",
                claim=str(sig),
                severity="MEDIUM",
                confidence=0.85,
                source_id=pdf_src_id,
            ))

        recon = result.get("reconciliation") or {}
        for rflag in recon.get("fraud_flags") or []:
            db.add(Finding(
                application_id=app_row.id,
                entity_type="company",
                entity_id=company.id,
                category="reconciliation",
                claim=str(rflag),
                severity=str(recon.get("fraud_level") or "HIGH").upper(),
                confidence=0.95,
                source_id=pdf_src_id,
            ))

        research = result.get("research_results") or {}
        for art in research.get("news_articles") or []:
            url = (art.get("url") or "").strip()
            snippet = (art.get("snippet") or "").strip()
            if not snippet:
                continue
            art_hash = _sha256_text(f"{url}|{snippet}")
            web_src = Source(
                url=url or None,
                title=art.get("title") or None,
                published_at=art.get("published_at") or art.get("published_date") or None,
                snapshot_path=None,
                hash=art_hash,
            )
            db.add(web_src)
            db.flush()

            ent_type = "company"
            ent_id = company.id
            if art.get("entity_type") == "person":
                p_match = (
                    (art.get("entity_din") and person_by_key.get(str(art["entity_din"])))
                    or (art.get("entity_name") and person_by_key.get(str(art["entity_name"]).lower()))
                )
                if p_match is not None:
                    ent_type = "person"
                    ent_id = p_match.id

            cat = art.get("category") or "adverse_media"
            sev = art.get("severity") or ("MEDIUM" if (research.get("negative_news") or 0) > 0 else "LOW")
            conf = float(art.get("entity_match_confidence") or 0.75)
            db.add(Finding(
                application_id=app_row.id,
                entity_type=ent_type,
                entity_id=ent_id,
                category=cat,
                claim=snippet[:500],
                severity=sev,
                confidence=conf,
                source_id=web_src.id,
            ))

        mca = result.get("mca_filings") or {}
        for gflag in mca.get("governance_flags") or []:
            db.add(Finding(
                application_id=app_row.id,
                entity_type="company",
                entity_id=company.id,
                category="mca_governance",
                claim=str(gflag)[:500],
                severity="HIGH",
                confidence=0.9,
                source_id=pdf_src_id,
            ))
        for psrc in mca.get("public_registry_sources") or []:
            p_url = (psrc.get("url") or "").strip()
            p_snip = (psrc.get("snippet") or "").strip()
            if not p_snip:
                continue
            reg_src = Source(
                url=p_url or None,
                title=psrc.get("title") or psrc.get("registry"),
                published_at=psrc.get("published_date") or None,
                snapshot_path=None,
                hash=_sha256_text(f"{p_url}|{p_snip}"),
            )
            db.add(reg_src)
            db.flush()
            db.add(Finding(
                application_id=app_row.id,
                entity_type="company",
                entity_id=company.id,
                category="mca_registry",
                claim=p_snip[:500],
                severity="LOW",
                confidence=0.85,
                source_id=reg_src.id,
            ))

        tri = result.get("triangulation") or {}
        for chk in tri.get("checks") or []:
            if chk.get("status") in ("FLAG", "WARNING"):
                db.add(Finding(
                    application_id=app_row.id,
                    entity_type="company",
                    entity_id=company.id,
                    category="triangulation",
                    claim=f"{chk.get('check')}: {chk.get('note')}"[:500],
                    severity="HIGH" if chk.get("status") == "FLAG" else "MEDIUM",
                    confidence=0.9,
                    source_id=pdf_src_id,
                ))

        circ = result.get("circular_trading") or {}
        if circ.get("available") and (circ.get("cycles_detected") or 0) > 0:
            db.add(Finding(
                application_id=app_row.id,
                entity_type="company",
                entity_id=company.id,
                category="circular_trading",
                claim=f"Circular trading cycles={circ['cycles_detected']}, path={circ.get('path')}, volume={circ.get('cycle_volume', 0)}"[:500],
                severity="HIGH",
                confidence=0.9,
                source_id=pdf_src_id,
            ))

        # Store Decision
        decision_obj = result.get("decision") or {}
        decision_code = (
            decision_obj.get("credit_decision")
            or result.get("final_credit_decision")
            or "CONDITIONAL_APPROVAL"
        )
        reasons = (
            [decision_obj["decision_rationale"]]
            if decision_obj.get("decision_rationale")
            else result.get("top_risk_factors") or []
        )
        dec_row = Decision(
            application_id=app_row.id,
            score=int(result.get("risk_score") or 0),
            rating=str(result.get("credit_rating") or "D"),
            default_probability=float(result.get("default_probability") or 0.0),
            fraud_risk=str(result.get("fraud_risk") or "low"),
            decision=decision_code,
            reasons_json=json.dumps(reasons),
            result_json=json.dumps(result),
        )
        db.add(dec_row)
        db.flush()

        return {
            "application_id": app_row.id,
            "company_id": company.id,
            "decision_id": dec_row.id,
        }


def list_applications(limit: int = 50) -> List[Dict[str, Any]]:
    init_db()
    with get_db() as db:
        apps = (
            db.query(Application)
            .order_by(Application.created_at.desc(), Application.id.desc())
            .limit(limit)
            .all()
        )
        out: List[Dict[str, Any]] = []
        for a in apps:
            dec = (
                db.query(Decision)
                .filter(Decision.application_id == a.id)
                .order_by(Decision.id.desc())
                .first()
            )
            out.append({
                "application_id": a.id,
                "request_id": a.request_id,
                "company_id": a.company_id,
                "company_name": a.company.name if a.company else "Unknown",
                "mode": a.mode,
                "status": a.status,
                "created_at": a.created_at.isoformat() if a.created_at else None,
                "score": dec.score if dec else None,
                "rating": dec.rating if dec else None,
                "decision": dec.override_decision or (dec.decision if dec else None),
                "raw_decision": dec.decision if dec else None,
                "reviewer": dec.reviewer if dec else None,
                "override_decision": dec.override_decision if dec else None,
            })
        return out


def get_application_detail(application_id: int) -> Optional[Dict[str, Any]]:
    init_db()
    with get_db() as db:
        app_row = db.query(Application).filter(Application.id == application_id).first()
        if not app_row:
            return None

        docs = db.query(Document).filter(Document.application_id == app_row.id).all()
        fins = db.query(Financial).filter(Financial.application_id == app_row.id).all()
        finds = db.query(Finding).filter(Finding.application_id == app_row.id).all()
        dec = (
            db.query(Decision)
            .filter(Decision.application_id == app_row.id)
            .order_by(Decision.id.desc())
            .first()
        )

        findings_out = []
        for f in finds:
            src = db.query(Source).filter(Source.id == f.source_id).first() if f.source_id else None
            findings_out.append({
                "id": f.id,
                "entity_type": f.entity_type,
                "entity_id": f.entity_id,
                "category": f.category,
                "claim": f.claim,
                "severity": f.severity,
                "confidence": f.confidence,
                "source": {
                    "id": src.id,
                    "url": src.url,
                    "title": src.title,
                    "published_at": src.published_at,
                    "hash": src.hash,
                } if src else None,
            })

        return {
            "application_id": app_row.id,
            "request_id": app_row.request_id,
            "mode": app_row.mode,
            "status": app_row.status,
            "created_at": app_row.created_at.isoformat() if app_row.created_at else None,
            "company": {
                "id": app_row.company.id,
                "name": app_row.company.name,
                "cin": app_row.company.cin,
                "pan": app_row.company.pan,
                "gstin": app_row.company.gstin,
                "industry": app_row.company.industry,
                "headquarters": app_row.company.headquarters,
                "year_of_incorporation": app_row.company.year_of_incorporation,
            } if app_row.company else None,
            "documents": [
                {
                    "id": d.id,
                    "type": d.type,
                    "fy": d.fy,
                    "filename": d.filename,
                    "file_path": d.file_path,
                    "sha256": d.sha256,
                }
                for d in docs
            ],
            "financials": [
                {"fy": fn.fy, "field": fn.field, "value": fn.value}
                for fn in fins
            ],
            "findings": findings_out,
            "decision": {
                "id": dec.id,
                "score": dec.score,
                "rating": dec.rating,
                "default_probability": dec.default_probability,
                "fraud_risk": dec.fraud_risk,
                "decision": dec.decision,
                "reasons": json.loads(dec.reasons_json) if dec.reasons_json else [],
                "reviewer": dec.reviewer,
                "override_decision": dec.override_decision,
                "override_reason": dec.override_reason,
                "reviewed_at": dec.reviewed_at.isoformat() if dec.reviewed_at else None,
            } if dec else None,
            "result": json.loads(dec.result_json) if (dec and dec.result_json) else None,
        }


def override_application_decision(
    application_id: int,
    reviewer: str,
    override_decision: str,
    override_reason: str,
) -> Optional[Dict[str, Any]]:
    init_db()
    with get_db() as db:
        dec = (
            db.query(Decision)
            .filter(Decision.application_id == application_id)
            .order_by(Decision.id.desc())
            .first()
        )
        if not dec:
            return None
        dec.reviewer = reviewer.strip()
        dec.override_decision = override_decision.strip().upper()
        dec.override_reason = override_reason.strip()
        dec.reviewed_at = datetime.now(timezone.utc)
        return {
            "application_id": application_id,
            "decision_id": dec.id,
            "original_decision": dec.decision,
            "override_decision": dec.override_decision,
            "reviewer": dec.reviewer,
            "override_reason": dec.override_reason,
            "reviewed_at": dec.reviewed_at.isoformat(),
        }
