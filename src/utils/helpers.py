"""
TowerIQ — Utility Helpers
Reusable functions used across the application.
"""

import hashlib
import io
import logging
import os
from datetime import datetime, timedelta
from typing import Any, Dict, List, Optional, Tuple, Union

import numpy as np
import pandas as pd

logger = logging.getLogger(__name__)


# ---------------------------------------------------------------------------
# Logging setup
# ---------------------------------------------------------------------------

def setup_logging(level: int = logging.INFO) -> None:
    """Configure root logging with a consistent format."""
    logging.basicConfig(
        level=level,
        format="%(asctime)s | %(levelname)-8s | %(name)s | %(message)s",
        datefmt="%Y-%m-%d %H:%M:%S",
    )


# ---------------------------------------------------------------------------
# DataFrame helpers
# ---------------------------------------------------------------------------

def safe_divide(numerator: Union[float, pd.Series],
                denominator: Union[float, pd.Series],
                default: float = 0.0) -> Union[float, pd.Series]:
    """Divide safely, returning *default* where the denominator is zero."""
    if isinstance(denominator, pd.Series):
        result = numerator / denominator.replace(0, np.nan)
        return result.fillna(default)
    if denominator == 0:
        return default
    return numerator / denominator


def pct_change_safe(current: float, previous: float) -> Optional[float]:
    """Return percentage change, None when previous is zero."""
    if previous == 0:
        return None
    return ((current - previous) / abs(previous)) * 100


def rolling_mean(series: pd.Series, window: int = 7) -> pd.Series:
    """Return a rolling mean with min_periods=1."""
    return series.rolling(window=window, min_periods=1).mean()


def detect_outliers_iqr(series: pd.Series,
                         factor: float = 1.5) -> pd.Series:
    """
    Return a boolean mask where True marks IQR-based outliers.
    Uses 1.5 × IQR fence by default.
    """
    q1 = series.quantile(0.25)
    q3 = series.quantile(0.75)
    iqr = q3 - q1
    lower = q1 - factor * iqr
    upper = q3 + factor * iqr
    return (series < lower) | (series > upper)


# ---------------------------------------------------------------------------
# Formatting helpers
# ---------------------------------------------------------------------------

def fmt_number(value: float, decimals: int = 1, suffix: str = "") -> str:
    """Format a number with thousand separators and optional suffix."""
    if value is None or (isinstance(value, float) and np.isnan(value)):
        return "—"
    if abs(value) >= 1_000_000:
        return f"{value / 1_000_000:.{decimals}f}M{suffix}"
    if abs(value) >= 1_000:
        return f"{value / 1_000:.{decimals}f}K{suffix}"
    return f"{value:.{decimals}f}{suffix}"


def fmt_currency(value: float, symbol: str = "₹") -> str:
    """Format a monetary value."""
    return f"{symbol}{fmt_number(value, decimals=0)}"


def fmt_pct(value: float, decimals: int = 1) -> str:
    """Format as a percentage string."""
    if value is None or (isinstance(value, float) and np.isnan(value)):
        return "—"
    sign = "+" if value > 0 else ""
    return f"{sign}{value:.{decimals}f}%"


def score_color(score: float) -> str:
    """Return a hex color based on efficiency score."""
    from src.utils.config import SCORE_BANDS
    for lo, hi, _, color in SCORE_BANDS:
        if lo <= score <= hi:
            return color
    return "#6b7280"


def score_label(score: float) -> str:
    """Return a text label based on efficiency score."""
    from src.utils.config import SCORE_BANDS
    for lo, hi, label, _ in SCORE_BANDS:
        if lo <= score <= hi:
            return label
    return "Unknown"


# ---------------------------------------------------------------------------
# Date / time helpers
# ---------------------------------------------------------------------------

def parse_timestamp(ts: Any) -> Optional[pd.Timestamp]:
    """Safely parse a timestamp value to pd.Timestamp, returning None on failure."""
    try:
        return pd.Timestamp(ts)
    except Exception:
        return None


def get_season(month: int) -> str:
    """Return season name for a given month (India-centric)."""
    if month in (12, 1, 2):
        return "Winter"
    if month in (3, 4, 5):
        return "Summer"
    if month in (6, 7, 8, 9):
        return "Monsoon"
    return "Post-Monsoon"


def date_range_label(start: pd.Timestamp, end: pd.Timestamp) -> str:
    """Return a human-readable date range string."""
    return f"{start.strftime('%d %b %Y')} – {end.strftime('%d %b %Y')}"


# ---------------------------------------------------------------------------
# File helpers
# ---------------------------------------------------------------------------

def file_hash(content: bytes) -> str:
    """Return MD5 hash of file content."""
    return hashlib.md5(content).hexdigest()


def ensure_dir(path: str) -> None:
    """Create directory if it does not exist."""
    os.makedirs(path, exist_ok=True)


def dataframe_to_csv_bytes(df: pd.DataFrame) -> bytes:
    """Convert a DataFrame to UTF-8 CSV bytes."""
    buf = io.BytesIO()
    df.to_csv(buf, index=False, encoding="utf-8")
    return buf.getvalue()


def dataframe_to_excel_bytes(dataframes: Dict[str, pd.DataFrame]) -> bytes:
    """Write multiple DataFrames to an Excel workbook and return bytes."""
    buf = io.BytesIO()
    with pd.ExcelWriter(buf, engine="openpyxl") as writer:
        for sheet_name, df in dataframes.items():
            safe_name = sheet_name[:31]  # Excel sheet name limit
            df.to_excel(writer, sheet_name=safe_name, index=False)
    return buf.getvalue()


# ---------------------------------------------------------------------------
# Statistical helpers
# ---------------------------------------------------------------------------

def compute_baseline(series: pd.Series, method: str = "median") -> float:
    """Return a baseline value from a series using median or mean."""
    if len(series) == 0:
        return 0.0
    if method == "mean":
        return float(series.mean())
    return float(series.median())


def deviation_pct(actual: float, baseline: float) -> float:
    """Return (actual - baseline) / |baseline| * 100."""
    if baseline == 0:
        return 0.0
    return ((actual - baseline) / abs(baseline)) * 100


def normalize_series(series: pd.Series) -> pd.Series:
    """Min-max normalize a series to [0, 1]."""
    mn, mx = series.min(), series.max()
    if mx == mn:
        return pd.Series(0.5, index=series.index)
    return (series - mn) / (mx - mn)


def clip_lower(series: pd.Series, threshold: float = 0.0) -> pd.Series:
    """Clip values below threshold to threshold."""
    return series.clip(lower=threshold)
