"""
TowerIQ — SQLite Database Layer
Stores dataset metadata, anomaly results, efficiency scores, and report history.
"""

import json
import logging
from datetime import datetime
from typing import Any, Dict, List, Optional

import pandas as pd
from sqlalchemy import (
    Column, DateTime, Float, Integer, String, Text, Boolean,
    create_engine, event, text,
)
from sqlalchemy.orm import DeclarativeBase, Session, sessionmaker

from src.utils.config import DB_PATH
from src.utils.helpers import ensure_dir
import os

logger = logging.getLogger(__name__)


# ---------------------------------------------------------------------------
# ORM Base and Models
# ---------------------------------------------------------------------------

class Base(DeclarativeBase):
    pass


class DatasetRecord(Base):
    __tablename__ = "datasets"
    id              = Column(Integer, primary_key=True, autoincrement=True)
    name            = Column(String(255), nullable=False)
    source          = Column(String(50))    # "demo" or "upload"
    rows            = Column(Integer)
    columns         = Column(Text)          # JSON list
    date_min        = Column(DateTime)
    date_max        = Column(DateTime)
    file_hash       = Column(String(64))
    created_at      = Column(DateTime, default=datetime.utcnow)
    data_quality    = Column(Float)
    is_active       = Column(Boolean, default=True)


class AnomalyRecord(Base):
    __tablename__ = "anomalies"
    id              = Column(Integer, primary_key=True, autoincrement=True)
    dataset_id      = Column(Integer)
    timestamp       = Column(DateTime)
    system          = Column(String(50))
    severity        = Column(String(20))
    deviation_pct   = Column(Float)
    observed_value  = Column(Float)
    expected_value  = Column(Float)
    explanation     = Column(Text)
    detected_at     = Column(DateTime, default=datetime.utcnow)


class EfficiencyRecord(Base):
    __tablename__ = "efficiency_scores"
    id              = Column(Integer, primary_key=True, autoincrement=True)
    dataset_id      = Column(Integer)
    overall_score   = Column(Float)
    energy_score    = Column(Float)
    water_score     = Column(Float)
    hvac_score      = Column(Float)
    operational_score = Column(Float)
    label           = Column(String(20))
    created_at      = Column(DateTime, default=datetime.utcnow)


class ReportRecord(Base):
    __tablename__ = "reports"
    id              = Column(Integer, primary_key=True, autoincrement=True)
    dataset_id      = Column(Integer)
    report_type     = Column(String(50))    # "pdf", "csv", "excel"
    generated_at    = Column(DateTime, default=datetime.utcnow)
    summary         = Column(Text)          # JSON


class RecommendationRecord(Base):
    __tablename__ = "recommendations"
    id              = Column(Integer, primary_key=True, autoincrement=True)
    dataset_id      = Column(Integer)
    rec_id          = Column(String(10))
    title           = Column(String(255))
    category        = Column(String(50))
    priority        = Column(String(20))
    annual_saving   = Column(Float)
    generated_at    = Column(DateTime, default=datetime.utcnow)


# ---------------------------------------------------------------------------
# Engine and session setup
# ---------------------------------------------------------------------------

_engine = None
_SessionLocal = None


def get_engine():
    global _engine
    if _engine is None:
        ensure_dir(os.path.dirname(DB_PATH))
        _engine = create_engine(
            f"sqlite:///{DB_PATH}",
            connect_args={"check_same_thread": False},
        )

        @event.listens_for(_engine, "connect")
        def set_sqlite_pragma(dbapi_conn, _):
            cursor = dbapi_conn.cursor()
            cursor.execute("PRAGMA journal_mode=WAL")
            cursor.execute("PRAGMA foreign_keys=ON")
            cursor.close()

        Base.metadata.create_all(_engine)
        logger.info("Database initialised at %s", DB_PATH)
    return _engine


def get_session() -> Session:
    global _SessionLocal
    if _SessionLocal is None:
        _SessionLocal = sessionmaker(bind=get_engine())
    return _SessionLocal()


# ---------------------------------------------------------------------------
# Public persistence functions
# ---------------------------------------------------------------------------

def save_dataset_record(
    name: str,
    source: str,
    df: pd.DataFrame,
    file_hash_val: str = "",
    data_quality: float = 100.0,
) -> int:
    """Persist dataset metadata and return the record ID."""
    session = get_session()
    try:
        date_min = None
        date_max = None
        if "timestamp" in df.columns:
            ts = pd.to_datetime(df["timestamp"])
            date_min = ts.min().to_pydatetime()
            date_max = ts.max().to_pydatetime()
        rec = DatasetRecord(
            name=name, source=source,
            rows=len(df), columns=json.dumps(list(df.columns)),
            date_min=date_min, date_max=date_max,
            file_hash=file_hash_val, data_quality=data_quality,
        )
        session.add(rec)
        session.commit()
        session.refresh(rec)
        logger.debug("Dataset record saved: id=%d", rec.id)
        return rec.id
    except Exception as exc:
        session.rollback()
        logger.exception("Failed to save dataset record: %s", exc)
        return -1
    finally:
        session.close()


def save_anomaly_records(dataset_id: int, anomaly_df: pd.DataFrame) -> None:
    """Persist anomaly records to the database."""
    if anomaly_df is None or len(anomaly_df) == 0:
        return
    session = get_session()
    try:
        for _, row in anomaly_df.iterrows():
            if row.get("anomaly_flag", 0) != 1:
                continue
            ts = row.get("timestamp")
            if ts is not None:
                ts = pd.Timestamp(ts).to_pydatetime()
            session.add(AnomalyRecord(
                dataset_id=dataset_id,
                timestamp=ts,
                system=str(row.get("anomaly_system", "Unknown")),
                severity=str(row.get("anomaly_severity", "Low")),
                deviation_pct=float(row.get("anomaly_deviation_pct", 0)),
                observed_value=float(row.get("electricity_kwh", 0)),
                expected_value=float(row.get("anomaly_expected", 0)),
                explanation=str(row.get("anomaly_explanation", "")),
            ))
        session.commit()
        logger.debug("Anomaly records saved for dataset_id=%d", dataset_id)
    except Exception as exc:
        session.rollback()
        logger.exception("Failed to save anomaly records: %s", exc)
    finally:
        session.close()


def save_efficiency_score(dataset_id: int, score_obj: Any) -> None:
    """Persist efficiency score to the database."""
    session = get_session()
    try:
        rec = EfficiencyRecord(
            dataset_id=dataset_id,
            overall_score=score_obj.overall,
            energy_score=score_obj.energy_score,
            water_score=score_obj.water_score,
            hvac_score=score_obj.hvac_score,
            operational_score=score_obj.operational_score,
            label=score_obj.label,
        )
        session.add(rec)
        session.commit()
    except Exception as exc:
        session.rollback()
        logger.exception("Failed to save efficiency score: %s", exc)
    finally:
        session.close()


def save_report_record(dataset_id: int, report_type: str, summary: Dict) -> None:
    """Record a generated report."""
    session = get_session()
    try:
        rec = ReportRecord(
            dataset_id=dataset_id,
            report_type=report_type,
            summary=json.dumps(summary),
        )
        session.add(rec)
        session.commit()
    except Exception as exc:
        session.rollback()
        logger.exception("Failed to save report record: %s", exc)
    finally:
        session.close()


def get_report_history(limit: int = 20) -> pd.DataFrame:
    """Return a DataFrame of recent report records."""
    session = get_session()
    try:
        result = session.execute(
            text("SELECT * FROM reports ORDER BY generated_at DESC LIMIT :limit"),
            {"limit": limit},
        )
        rows = result.fetchall()
        if not rows:
            return pd.DataFrame()
        return pd.DataFrame(rows, columns=result.keys())
    except Exception as exc:
        logger.exception("Failed to fetch report history: %s", exc)
        return pd.DataFrame()
    finally:
        session.close()


def get_dataset_history(limit: int = 20) -> pd.DataFrame:
    """Return a DataFrame of recent dataset records."""
    session = get_session()
    try:
        result = session.execute(
            text("SELECT * FROM datasets ORDER BY created_at DESC LIMIT :limit"),
            {"limit": limit},
        )
        rows = result.fetchall()
        if not rows:
            return pd.DataFrame()
        return pd.DataFrame(rows, columns=result.keys())
    except Exception as exc:
        logger.exception("Failed to fetch dataset history: %s", exc)
        return pd.DataFrame()
    finally:
        session.close()
