"""
TowerIQ — Data Preprocessing
Cleans, imputes, and prepares a validated DataFrame for ML and analytics.
"""

import logging
from typing import Dict, List, Optional, Tuple

import numpy as np
import pandas as pd

from src.utils.helpers import get_season

logger = logging.getLogger(__name__)


# ---------------------------------------------------------------------------
# Main preprocessing pipeline
# ---------------------------------------------------------------------------

def preprocess(df: pd.DataFrame) -> pd.DataFrame:
    """
    Full preprocessing pipeline.

    Steps:
    1. Ensure timestamp is datetime and sorted.
    2. Add calendar / time features.
    3. Impute missing values.
    4. Clip negative consumption values.
    5. Add derived features (per-occupant ratios, rolling averages, etc.)

    Returns a new DataFrame — does not modify the input.
    """
    logger.info("Preprocessing: input shape %s", df.shape)
    df = df.copy()

    # -- 1. Timestamp -------------------------------------------------------
    if "timestamp" in df.columns:
        df["timestamp"] = pd.to_datetime(df["timestamp"], errors="coerce")
        df = df.dropna(subset=["timestamp"])
        df = df.sort_values("timestamp").reset_index(drop=True)
    else:
        logger.warning("No 'timestamp' column — skipping time features.")
        return df

    # -- 2. Calendar features -----------------------------------------------
    df = _add_time_features(df)

    # -- 3. Imputation -------------------------------------------------------
    df = _impute(df)

    # -- 4. Clip negatives ---------------------------------------------------
    for col in ["electricity_kwh", "water_kl", "hvac_kwh",
                 "equipment_load_kw", "peak_demand_kva", "occupancy"]:
        if col in df.columns:
            df[col] = df[col].clip(lower=0)

    # -- 5. Derived features -------------------------------------------------
    df = _add_derived_features(df)

    logger.info("Preprocessing complete: output shape %s", df.shape)
    return df


# ---------------------------------------------------------------------------
# Step implementations
# ---------------------------------------------------------------------------

def _add_time_features(df: pd.DataFrame) -> pd.DataFrame:
    """Add calendar decomposition features."""
    ts = df["timestamp"]
    df["hour"]           = ts.dt.hour.fillna(12).astype(int)
    df["day"]            = ts.dt.day.astype(int)
    df["day_of_week"]    = ts.dt.dayofweek.astype(int)      # 0=Mon
    df["week_of_year"]   = ts.dt.isocalendar().week.astype(int)
    df["month"]          = ts.dt.month.astype(int)
    df["quarter"]        = ts.dt.quarter.astype(int)
    df["year"]           = ts.dt.year.astype(int)
    df["is_weekend"]     = (df["day_of_week"] >= 5).astype(int)
    df["is_weekday"]     = (df["day_of_week"] < 5).astype(int)
    df["season"]         = df["month"].apply(get_season)
    df["season_code"]    = df["season"].map(
        {"Winter": 0, "Summer": 1, "Monsoon": 2, "Post-Monsoon": 3}
    ).fillna(0).astype(int)
    df["day_of_year"]    = ts.dt.dayofyear.astype(int)
    return df


def _impute(df: pd.DataFrame) -> pd.DataFrame:
    """
    Impute missing values:
    - Numeric: linear interpolation then forward/backward fill.
    - Categorical: mode fill.
    """
    num_cols = df.select_dtypes(include=[np.number]).columns.tolist()
    if num_cols:
        df[num_cols] = df[num_cols].interpolate(method="linear", limit_direction="both")
        df[num_cols] = df[num_cols].ffill().bfill()

    cat_cols = df.select_dtypes(include=["object", "category"]).columns.tolist()
    for col in cat_cols:
        if col in ("timestamp", "data_source", "season"):
            continue
        mode = df[col].mode()
        if len(mode):
            df[col] = df[col].fillna(mode.iloc[0])

    return df


def _add_derived_features(df: pd.DataFrame) -> pd.DataFrame:
    """Add engineered features used in modelling and analytics."""

    # Operating hour normalised consumption
    op_hours = df.get("operating_hours", pd.Series(12, index=df.index)).clip(lower=1)
    if "electricity_kwh" in df.columns:
        df["elec_per_hour"] = (df["electricity_kwh"] / op_hours).round(2)

    # Per-occupant consumption
    occ = df.get("occupancy", pd.Series(1, index=df.index)).replace(0, np.nan)
    if "electricity_kwh" in df.columns:
        df["elec_per_occupant"] = (df["electricity_kwh"] / occ).round(3)
    if "water_kl" in df.columns:
        df["water_per_occupant"] = (df["water_kl"] / occ).round(3)

    # HVAC share of total electricity
    if "hvac_kwh" in df.columns and "electricity_kwh" in df.columns:
        total_elec = df["electricity_kwh"].replace(0, np.nan)
        df["hvac_share"] = (df["hvac_kwh"] / total_elec * 100).round(2)

    # Rolling 7-day averages
    if "electricity_kwh" in df.columns:
        df["elec_7d_avg"] = (
            df["electricity_kwh"].rolling(7, min_periods=1).mean().round(2)
        )
        df["elec_7d_std"] = (
            df["electricity_kwh"].rolling(7, min_periods=1).std().fillna(0).round(2)
        )
    if "water_kl" in df.columns:
        df["water_7d_avg"] = (
            df["water_kl"].rolling(7, min_periods=1).mean().round(2)
        )

    # Lag features (previous day)
    if "electricity_kwh" in df.columns:
        df["elec_lag1"] = df["electricity_kwh"].shift(1).bfill()
        df["elec_lag7"] = df["electricity_kwh"].shift(7).bfill()
    if "water_kl" in df.columns:
        df["water_lag1"] = df["water_kl"].shift(1).bfill()

    # Cooling degree days (base 18 °C)
    if "outdoor_temp_c" in df.columns:
        df["cdd"] = (df["outdoor_temp_c"] - 18).clip(lower=0).round(2)
        df["hdd"] = (18 - df["outdoor_temp_c"]).clip(lower=0).round(2)

    # Intensity (kWh/sqft/day) — only if area known
    building_area = 400_000  # sqft default
    if "electricity_kwh" in df.columns:
        df["energy_intensity"] = (df["electricity_kwh"] / building_area * 1000).round(4)

    return df


# ---------------------------------------------------------------------------
# Split helper for time-aware train/test
# ---------------------------------------------------------------------------

def time_split(df: pd.DataFrame, test_frac: float = 0.2) -> Tuple[pd.DataFrame, pd.DataFrame]:
    """
    Split *df* chronologically: earliest (1-test_frac) → train, rest → test.
    """
    split_idx = int(len(df) * (1 - test_frac))
    return df.iloc[:split_idx].copy(), df.iloc[split_idx:].copy()
