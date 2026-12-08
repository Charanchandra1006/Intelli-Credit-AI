"""NeonDB PostgreSQL database configuration (no SQLite fallback)."""
import os
from contextlib import contextmanager
from dotenv import load_dotenv
from sqlalchemy import create_engine, event
from sqlalchemy.orm import sessionmaker, declarative_base

from db.neon_ws import get_or_start_bridge

load_dotenv()


def get_database_url() -> str:
    """Validate and normalize NeonDB PostgreSQL DATABASE_URL."""
    raw = (os.getenv("DATABASE_URL") or "").strip()
    if not raw:
        raise RuntimeError(
            "DATABASE_URL is not configured. Set your NeonDB PostgreSQL URL in .env."
        )
    if raw.startswith("sqlite"):
        raise RuntimeError(
            "SQLite is disabled. Configure DATABASE_URL with a NeonDB PostgreSQL connection string."
        )
    if raw.startswith("postgres://"):
        return "postgresql+psycopg://" + raw[len("postgres://"):]
    if raw.startswith("postgresql://"):
        return "postgresql+psycopg://" + raw[len("postgresql://"):]
    if raw.startswith("postgresql+psycopg://"):
        return raw
    raise RuntimeError(
        "Unsupported DATABASE_URL scheme. Expected postgres:// or postgresql:// for NeonDB."
    )


DATABASE_URL = get_database_url()

engine = create_engine(
    DATABASE_URL,
    pool_pre_ping=True,
    pool_recycle=300,
    pool_size=5,
    max_overflow=10,
)


@event.listens_for(engine, "do_connect")
def _route_neon_via_ws_if_blocked(_dialect, _conn_rec, _cargs, cparams) -> None:
    """Transparently route NeonDB over port 443 WebSockets if port 5432 is blocked."""
    host = cparams.get("host")
    port = int(cparams.get("port") or 5432)
    bridge = get_or_start_bridge(host, port)
    if bridge is not None:
        cparams["host"] = "127.0.0.1"
        cparams["port"] = bridge.port
        cparams["sslmode"] = "disable"
        cparams.pop("channel_binding", None)


SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
Base = declarative_base()
_initialized_engines = set()


def init_db() -> None:
    """Create all tables in NeonDB if they do not exist (cached per engine)."""
    eng_id = id(engine)
    if eng_id in _initialized_engines:
        return
    import db.models  # noqa: F401
    Base.metadata.create_all(bind=engine)
    _initialized_engines.add(eng_id)


@contextmanager
def get_db():
    db = SessionLocal()
    try:
        yield db
        db.commit()
    except Exception:
        db.rollback()
        raise
    finally:
        db.close()
