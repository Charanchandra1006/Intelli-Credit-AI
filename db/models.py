"""SQLAlchemy ORM schema for Intelli-Credit (portable across SQLite and PostgreSQL)."""
from datetime import datetime, timezone
from sqlalchemy import (
    Column, Integer, String, Float, Text, DateTime, ForeignKey, Index
)
from sqlalchemy.orm import relationship
from db.database import Base


def _utcnow() -> datetime:
    return datetime.now(timezone.utc)


class Company(Base):
    __tablename__ = "companies"

    id = Column(Integer, primary_key=True, autoincrement=True)
    name = Column(String(255), nullable=False, index=True)
    cin = Column(String(32), nullable=True, index=True)
    pan = Column(String(16), nullable=True, index=True)
    gstin = Column(String(20), nullable=True, index=True)
    status = Column(String(64), default="active")
    industry = Column(String(255), nullable=True)
    headquarters = Column(String(255), nullable=True)
    year_of_incorporation = Column(Integer, nullable=True)
    created_at = Column(DateTime(timezone=True), default=_utcnow, nullable=False)

    applications = relationship("Application", back_populates="company")


class Person(Base):
    __tablename__ = "people"

    id = Column(Integer, primary_key=True, autoincrement=True)
    name = Column(String(255), nullable=False, index=True)
    din = Column(String(16), nullable=True, index=True)
    pan = Column(String(16), nullable=True, index=True)
    created_at = Column(DateTime(timezone=True), default=_utcnow, nullable=False)


class Source(Base):
    __tablename__ = "sources"

    id = Column(Integer, primary_key=True, autoincrement=True)
    url = Column(Text, nullable=True)
    title = Column(Text, nullable=True)
    published_at = Column(String(64), nullable=True)
    retrieved_at = Column(DateTime(timezone=True), default=_utcnow, nullable=False)
    snapshot_path = Column(Text, nullable=True)
    hash = Column(String(64), nullable=False, index=True)


class Relationship(Base):
    __tablename__ = "relationships"

    id = Column(Integer, primary_key=True, autoincrement=True)
    from_type = Column(String(32), nullable=False)  # company | person
    from_id = Column(Integer, nullable=False)
    to_type = Column(String(32), nullable=False)    # company | person
    to_id = Column(Integer, nullable=False)
    type = Column(String(64), nullable=False)       # director_of | subsidiary_of | promoter_of
    designation = Column(String(128), nullable=True)
    source_id = Column(Integer, ForeignKey("sources.id"), nullable=True)
    created_at = Column(DateTime(timezone=True), default=_utcnow, nullable=False)

    __table_args__ = (
        Index("ix_rel_endpoints", "from_type", "from_id", "to_type", "to_id", "type"),
    )


class Application(Base):
    __tablename__ = "applications"

    id = Column(Integer, primary_key=True, autoincrement=True)
    request_id = Column(String(64), unique=True, nullable=False, index=True)
    company_id = Column(Integer, ForeignKey("companies.id"), nullable=False)
    mode = Column(String(32), default="pdf_only")  # pdf_only | caf
    caf_json = Column(Text, nullable=True)
    status = Column(String(32), default="running")  # running | complete | failed
    created_at = Column(DateTime(timezone=True), default=_utcnow, nullable=False)

    company = relationship("Company", back_populates="applications")
    documents = relationship("Document", back_populates="application")
    decisions = relationship("Decision", back_populates="application")


class Document(Base):
    __tablename__ = "documents"

    id = Column(Integer, primary_key=True, autoincrement=True)
    application_id = Column(Integer, ForeignKey("applications.id"), nullable=True)
    company_id = Column(Integer, ForeignKey("companies.id"), nullable=False)
    type = Column(String(64), nullable=False)  # annual_report | gst_return | bank_statement
    fy = Column(String(32), nullable=True)
    filename = Column(String(255), nullable=False)
    file_path = Column(Text, nullable=False)
    sha256 = Column(String(64), nullable=False, index=True)
    created_at = Column(DateTime(timezone=True), default=_utcnow, nullable=False)

    application = relationship("Application", back_populates="documents")


class Financial(Base):
    __tablename__ = "financials"

    id = Column(Integer, primary_key=True, autoincrement=True)
    application_id = Column(Integer, ForeignKey("applications.id"), nullable=False, index=True)
    company_id = Column(Integer, ForeignKey("companies.id"), nullable=False, index=True)
    fy = Column(String(32), nullable=True)
    field = Column(String(64), nullable=False)
    value = Column(Float, nullable=True)
    page_ref = Column(String(64), nullable=True)
    doc_id = Column(Integer, ForeignKey("documents.id"), nullable=True)


class Finding(Base):
    __tablename__ = "findings"

    id = Column(Integer, primary_key=True, autoincrement=True)
    application_id = Column(Integer, ForeignKey("applications.id"), nullable=False, index=True)
    entity_type = Column(String(32), nullable=False)  # company | person
    entity_id = Column(Integer, nullable=False, index=True)
    category = Column(String(64), nullable=False)     # fraud | early_warning | adverse_media | reconciliation | stress | corporate_network
    claim = Column(Text, nullable=False)
    severity = Column(String(32), default="MEDIUM")   # LOW | MEDIUM | HIGH
    confidence = Column(Float, default=0.8)
    source_id = Column(Integer, ForeignKey("sources.id"), nullable=True)
    created_at = Column(DateTime(timezone=True), default=_utcnow, nullable=False)


class Decision(Base):
    __tablename__ = "decisions"

    id = Column(Integer, primary_key=True, autoincrement=True)
    application_id = Column(Integer, ForeignKey("applications.id"), nullable=False, index=True)
    score = Column(Integer, nullable=False)
    rating = Column(String(16), nullable=False)
    default_probability = Column(Float, nullable=True)
    fraud_risk = Column(String(32), nullable=True)
    decision = Column(String(64), nullable=False)
    reasons_json = Column(Text, nullable=True)
    result_json = Column(Text, nullable=True)
    reviewer = Column(String(128), nullable=True)
    override_decision = Column(String(64), nullable=True)
    override_reason = Column(Text, nullable=True)
    reviewed_at = Column(DateTime(timezone=True), nullable=True)
    created_at = Column(DateTime(timezone=True), default=_utcnow, nullable=False)

    application = relationship("Application", back_populates="decisions")
