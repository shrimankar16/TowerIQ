"""
TowerIQ — Data Loader
Handles loading data from CSV, Excel, or the synthetic demo dataset.
"""

import io
import logging
import os
from typing import Dict, Optional, Tuple

import pandas as pd

from src.data.synthetic_data import generate_synthetic_dataset
from src.data.validation import validate_dataframe, apply_cleaning, ValidationReport
from src.data.preprocessing import preprocess
from src.utils.config import DEMO_DATA_DIR, MAX_UPLOAD_SIZE_BYTES

logger = logging.getLogger(__name__)


# ---------------------------------------------------------------------------
# Public API
# ---------------------------------------------------------------------------

def load_demo_data(force_regenerate: bool = False) -> Tuple[pd.DataFrame, ValidationReport]:
    """
    Load (or regenerate) the synthetic demonstration dataset.

    Returns (processed_df, validation_report).
    """
    cache_path = os.path.join(DEMO_DATA_DIR, "synthetic_demo.csv")

    if not force_regenerate and os.path.exists(cache_path):
        logger.info("Loading cached synthetic demo data from %s", cache_path)
        raw = pd.read_csv(cache_path)
    else:
        logger.info("Generating fresh synthetic demo data …")
        raw = generate_synthetic_dataset(days=365, save=True)

    report = validate_dataframe(raw)
    cleaned = apply_cleaning(raw, report)
    processed = preprocess(cleaned)
    return processed, report


def load_uploaded_file(
    file_content: bytes,
    filename: str,
    column_mapping: Optional[Dict[str, str]] = None,
) -> Tuple[Optional[pd.DataFrame], ValidationReport]:
    """
    Load a user-uploaded CSV or Excel file.

    Parameters
    ----------
    file_content:    Raw file bytes.
    filename:        Original filename (used to detect format).
    column_mapping:  Optional dict mapping user column names → standard column names.

    Returns (processed_df, validation_report).  df is None if loading fails.
    """
    if len(file_content) > MAX_UPLOAD_SIZE_BYTES:
        from src.data.validation import ValidationReport
        return None, _error_report(f"File exceeds the {MAX_UPLOAD_SIZE_BYTES // (1024*1024)} MB limit.")

    ext = os.path.splitext(filename)[-1].lower()

    try:
        if ext in (".csv", ".txt"):
            raw = pd.read_csv(io.BytesIO(file_content))
        elif ext in (".xlsx", ".xls"):
            raw = pd.read_excel(io.BytesIO(file_content))
        else:
            return None, _error_report(f"Unsupported file format: {ext}")
    except Exception as exc:
        logger.exception("Failed to read uploaded file: %s", exc)
        return None, _error_report(f"Could not read file: {exc}")

    # Apply column mapping before validation
    if column_mapping:
        raw = raw.rename(columns=column_mapping)

    report = validate_dataframe(raw)
    if not report.is_valid:
        logger.warning("Uploaded file failed validation: %s", report.errors)
        # Still try to clean and return partial data
    cleaned = apply_cleaning(raw, report)
    if len(cleaned) == 0:
        return None, report

    processed = preprocess(cleaned)
    return processed, report


def load_csv_from_path(path: str) -> Tuple[Optional[pd.DataFrame], ValidationReport]:
    """Load a CSV directly from a filesystem path (used in tests)."""
    try:
        with open(path, "rb") as fh:
            content = fh.read()
        return load_uploaded_file(content, os.path.basename(path))
    except FileNotFoundError:
        return None, _error_report(f"File not found: {path}")


# ---------------------------------------------------------------------------
# Private helpers
# ---------------------------------------------------------------------------

def _error_report(message: str) -> ValidationReport:
    """Create a minimal failed ValidationReport with a single error."""
    from src.data.validation import ValidationReport
    return ValidationReport(
        is_valid=False, row_count=0, column_count=0,
        missing_required=[], extra_columns=[], column_issues=[],
        missing_value_summary={}, duplicate_timestamps=0, timestamp_gaps=0,
        negative_counts={}, data_quality_score=0.0,
        warnings=[], errors=[message], infos=[],
        sufficient_for_ml=False, date_range=None,
    )
