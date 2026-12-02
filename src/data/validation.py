"""
TowerIQ — Data Validation Module
Validates uploaded or generated DataFrames and returns a structured report.
"""

import logging
from dataclasses import dataclass, field
from typing import Dict, List, Optional, Tuple

import numpy as np
import pandas as pd

from src.utils.config import REQUIRED_COLUMNS, STANDARD_COLUMNS, MIN_TRAINING_ROWS

logger = logging.getLogger(__name__)


# ---------------------------------------------------------------------------
# Result dataclasses
# ---------------------------------------------------------------------------

@dataclass
class ColumnIssue:
    column: str
    issue_type: str          # "missing", "wrong_type", "all_null", "constant", "negatives"
    severity: str            # "error", "warning", "info"
    message: str


@dataclass
class ValidationReport:
    is_valid: bool
    row_count: int
    column_count: int
    missing_required: List[str]
    extra_columns: List[str]
    column_issues: List[ColumnIssue]
    missing_value_summary: Dict[str, float]   # col → pct missing
    duplicate_timestamps: int
    timestamp_gaps: int
    negative_counts: Dict[str, int]
    data_quality_score: float                 # 0–100
    warnings: List[str]
    errors: List[str]
    infos: List[str]
    sufficient_for_ml: bool
    date_range: Optional[Tuple[pd.Timestamp, pd.Timestamp]]


# ---------------------------------------------------------------------------
# Main validation function
# ---------------------------------------------------------------------------

def validate_dataframe(df: pd.DataFrame) -> ValidationReport:
    """
    Validate *df* against TowerIQ's expected schema.

    Returns a ValidationReport containing issues, scores, and flags.
    """
    errors:   List[str] = []
    warnings: List[str] = []
    infos:    List[str] = []
    col_issues: List[ColumnIssue] = []

    # --- Basic checks -------------------------------------------------------
    if df is None or len(df) == 0:
        return ValidationReport(
            is_valid=False, row_count=0, column_count=0,
            missing_required=list(REQUIRED_COLUMNS), extra_columns=[],
            column_issues=[], missing_value_summary={},
            duplicate_timestamps=0, timestamp_gaps=0, negative_counts={},
            data_quality_score=0.0, warnings=[], errors=["DataFrame is empty."],
            infos=[], sufficient_for_ml=False, date_range=None,
        )

    cols_lower = {c.lower(): c for c in df.columns}
    df = _normalise_column_names(df)

    # --- Required columns ---------------------------------------------------
    missing_req = [c for c in REQUIRED_COLUMNS if c not in df.columns]
    if missing_req:
        for c in missing_req:
            errors.append(f"Required column '{c}' is missing.")
            col_issues.append(ColumnIssue(c, "missing", "error",
                                           f"Column '{c}' is required but not found."))

    # Extra columns (informational)
    standard_set = set(STANDARD_COLUMNS)
    extra_cols = [c for c in df.columns if c not in standard_set
                  and c not in ("data_source",)]
    if extra_cols:
        infos.append(f"Unrecognised columns (will be ignored): {', '.join(extra_cols)}")

    # --- Timestamp validation -----------------------------------------------
    date_range = None
    dup_ts = 0
    ts_gaps = 0

    if "timestamp" in df.columns:
        try:
            df["timestamp"] = pd.to_datetime(df["timestamp"], errors="coerce")
            null_ts = df["timestamp"].isna().sum()
            if null_ts > 0:
                warnings.append(f"{null_ts} timestamp(s) could not be parsed and will be dropped.")
            df = df.dropna(subset=["timestamp"])
            df = df.sort_values("timestamp")

            dup_ts = int(df["timestamp"].duplicated().sum())
            if dup_ts:
                warnings.append(f"{dup_ts} duplicate timestamp(s) detected.")

            if len(df) >= 2:
                date_range = (df["timestamp"].min(), df["timestamp"].max())
                # Detect gaps (> 2 days between consecutive rows in daily data)
                diffs = df["timestamp"].diff().dropna()
                expected_freq = diffs.mode()[0] if len(diffs) else pd.Timedelta("1D")
                ts_gaps = int((diffs > expected_freq * 2).sum())
                if ts_gaps:
                    warnings.append(f"{ts_gaps} potential timestamp gap(s) detected.")
        except Exception as exc:
            errors.append(f"Timestamp parsing failed: {exc}")
    else:
        warnings.append("No 'timestamp' column found — time-series analysis will be limited.")

    # --- Missing values -------------------------------------------------------
    mv_summary: Dict[str, float] = {}
    for col in df.columns:
        pct = df[col].isna().mean() * 100
        if pct > 0:
            mv_summary[col] = round(pct, 2)
        if pct > 50:
            warnings.append(f"Column '{col}' has {pct:.0f}% missing values.")
            col_issues.append(ColumnIssue(col, "high_missing", "warning",
                                           f"{pct:.0f}% of values are missing."))
        elif pct > 20:
            warnings.append(f"Column '{col}' has {pct:.0f}% missing values.")

    # --- Numeric columns: negatives, constants ------------------------------
    negative_counts: Dict[str, int] = {}
    numeric_consumption = ["electricity_kwh", "water_kl", "hvac_kwh",
                            "occupancy", "peak_demand_kva", "equipment_load_kw"]
    for col in numeric_consumption:
        if col not in df.columns:
            continue
        series = pd.to_numeric(df[col], errors="coerce")
        negs = int((series < 0).sum())
        if negs:
            negative_counts[col] = negs
            warnings.append(f"{negs} negative value(s) in '{col}' — will be clipped to 0.")
            col_issues.append(ColumnIssue(col, "negatives", "warning",
                                           f"{negs} negative values found."))
        if series.dropna().nunique() == 1:
            warnings.append(f"Column '{col}' has a constant value — no variance detected.")
            col_issues.append(ColumnIssue(col, "constant", "warning",
                                           "Column has constant value."))

    # --- Row count -----------------------------------------------------------
    row_count = len(df)
    if row_count < MIN_TRAINING_ROWS:
        warnings.append(
            f"Only {row_count} rows found. At least {MIN_TRAINING_ROWS} needed for ML training."
        )

    sufficient_for_ml = (row_count >= MIN_TRAINING_ROWS and not missing_req)

    # --- Data quality score --------------------------------------------------
    dqs = _compute_data_quality_score(df, missing_req, mv_summary,
                                       negative_counts, dup_ts, ts_gaps)

    is_valid = len(errors) == 0

    logger.info(
        "Validation complete — valid=%s, rows=%d, DQS=%.1f, ML-ready=%s",
        is_valid, row_count, dqs, sufficient_for_ml,
    )

    return ValidationReport(
        is_valid=is_valid,
        row_count=row_count,
        column_count=len(df.columns),
        missing_required=missing_req,
        extra_columns=extra_cols,
        column_issues=col_issues,
        missing_value_summary=mv_summary,
        duplicate_timestamps=dup_ts,
        timestamp_gaps=ts_gaps,
        negative_counts=negative_counts,
        data_quality_score=dqs,
        warnings=warnings,
        errors=errors,
        infos=infos,
        sufficient_for_ml=sufficient_for_ml,
        date_range=date_range,
    )


# ---------------------------------------------------------------------------
# Private helpers
# ---------------------------------------------------------------------------

def _normalise_column_names(df: pd.DataFrame) -> pd.DataFrame:
    """Lower-case and strip column names, replace spaces with underscores."""
    df = df.copy()
    df.columns = [str(c).strip().lower().replace(" ", "_") for c in df.columns]
    return df


def _compute_data_quality_score(
    df: pd.DataFrame,
    missing_req: List[str],
    mv_summary: Dict[str, float],
    negative_counts: Dict[str, int],
    dup_ts: int,
    ts_gaps: int,
) -> float:
    """
    Compute a 0–100 data quality score.

    Deductions:
    - Required column missing: 20 pts each
    - Average missing value pct: up to 20 pts
    - Negatives in consumption cols: 5 pts each col
    - Duplicate timestamps: up to 10 pts
    - Timestamp gaps: up to 10 pts
    """
    score = 100.0
    score -= len(missing_req) * 20
    if mv_summary:
        avg_missing = np.mean(list(mv_summary.values()))
        score -= min(avg_missing, 20)
    score -= min(len(negative_counts) * 5, 15)
    if dup_ts:
        score -= min(dup_ts / max(len(df), 1) * 100, 10)
    if ts_gaps:
        score -= min(ts_gaps / max(len(df), 1) * 100, 10)
    return max(0.0, min(100.0, round(score, 1)))


def apply_cleaning(df: pd.DataFrame, report: ValidationReport) -> pd.DataFrame:
    """
    Apply standard cleaning operations based on the validation report.

    Returns a cleaned copy of *df*.
    """
    df = df.copy()
    df = _normalise_column_names(df)

    if "timestamp" in df.columns:
        df["timestamp"] = pd.to_datetime(df["timestamp"], errors="coerce")
        df = df.dropna(subset=["timestamp"])
        df = df.drop_duplicates(subset=["timestamp"], keep="first")
        df = df.sort_values("timestamp").reset_index(drop=True)

    # Clip negatives
    for col in ["electricity_kwh", "water_kl", "hvac_kwh",
                 "occupancy", "peak_demand_kva", "equipment_load_kw"]:
        if col in df.columns:
            df[col] = pd.to_numeric(df[col], errors="coerce").clip(lower=0)

    # Fill missing numeric with interpolation then forward-fill
    num_cols = df.select_dtypes(include=[np.number]).columns.tolist()
    df[num_cols] = df[num_cols].interpolate(method="linear", limit_direction="both")
    df[num_cols] = df[num_cols].ffill().bfill()

    return df
