"""
TowerIQ — Feature Engineering
Builds ML-ready feature matrices for electricity and water prediction models.
"""

import logging
from typing import List, Optional, Tuple

import numpy as np
import pandas as pd
from sklearn.preprocessing import StandardScaler

logger = logging.getLogger(__name__)

# ---------------------------------------------------------------------------
# Feature definitions
# ---------------------------------------------------------------------------

ENERGY_FEATURES = [
    "day_of_week", "month", "is_weekend", "season_code",
    "day_of_year", "week_of_year",
    "outdoor_temp_c", "indoor_temp_c", "humidity_pct",
    "occupancy", "operating_hours", "equipment_load_kw",
    "hvac_kwh", "cdd", "hdd",
    "elec_lag1", "elec_lag7", "elec_7d_avg",
]

WATER_FEATURES = [
    "day_of_week", "month", "is_weekend", "season_code",
    "day_of_year",
    "occupancy", "operating_hours",
    "outdoor_temp_c", "humidity_pct",
    "water_lag1", "water_7d_avg",
]


# ---------------------------------------------------------------------------
# Public functions
# ---------------------------------------------------------------------------

def build_energy_features(
    df: pd.DataFrame,
    target_col: str = "electricity_kwh",
) -> Tuple[pd.DataFrame, pd.Series, List[str]]:
    """
    Return (X, y, feature_names) for electricity prediction.

    Only columns present in *df* are included, so the function degrades
    gracefully when optional columns are absent.
    """
    available = [f for f in ENERGY_FEATURES if f in df.columns]
    df_clean = df.dropna(subset=[target_col] + available)

    X = df_clean[available].copy()
    y = df_clean[target_col].copy()

    logger.info("Energy features: %d samples × %d features", len(X), len(available))
    return X, y, available


def build_water_features(
    df: pd.DataFrame,
    target_col: str = "water_kl",
) -> Tuple[pd.DataFrame, pd.Series, List[str]]:
    """
    Return (X, y, feature_names) for water prediction.
    """
    available = [f for f in WATER_FEATURES if f in df.columns]
    df_clean = df.dropna(subset=[target_col] + available)

    X = df_clean[available].copy()
    y = df_clean[target_col].copy()

    logger.info("Water features: %d samples × %d features", len(X), len(available))
    return X, y, available


def build_anomaly_features(df: pd.DataFrame) -> Tuple[pd.DataFrame, List[str]]:
    """
    Build feature matrix for Isolation Forest anomaly detection.
    Uses all available consumption and operational columns.
    """
    candidate_cols = [
        "electricity_kwh", "water_kl", "hvac_kwh", "peak_demand_kva",
        "equipment_load_kw", "occupancy", "hvac_hours",
        "elec_per_occupant", "water_per_occupant", "hvac_share",
        "elec_7d_avg", "water_7d_avg",
        "outdoor_temp_c", "indoor_temp_c", "humidity_pct",
        "is_weekend", "season_code",
    ]
    available = [c for c in candidate_cols if c in df.columns]
    df_clean = df[available].dropna(how="all")
    df_clean = df_clean.fillna(df_clean.median(numeric_only=True))

    logger.info("Anomaly features: %d samples × %d features", len(df_clean), len(available))
    return df_clean, available


def scale_features(
    X_train: pd.DataFrame,
    X_test: Optional[pd.DataFrame] = None,
) -> Tuple[np.ndarray, Optional[np.ndarray], StandardScaler]:
    """
    StandardScaler fit on X_train, optionally transform X_test.

    Returns (X_train_scaled, X_test_scaled | None, scaler).
    """
    scaler = StandardScaler()
    X_train_scaled = scaler.fit_transform(X_train)
    X_test_scaled  = scaler.transform(X_test) if X_test is not None else None
    return X_train_scaled, X_test_scaled, scaler


def build_forecast_features(
    df: pd.DataFrame,
    horizon_days: int = 7,
) -> pd.DataFrame:
    """
    Build a future feature DataFrame for forecasting *horizon_days* ahead.
    Uses the last row's context and extends calendar features.
    """
    if len(df) == 0:
        return pd.DataFrame()

    last_ts = pd.to_datetime(df["timestamp"].max())
    future_dates = pd.date_range(
        start=last_ts + pd.Timedelta(days=1),
        periods=horizon_days, freq="D"
    )

    future = pd.DataFrame({"timestamp": future_dates})
    future["day_of_week"]  = future["timestamp"].dt.dayofweek
    future["month"]        = future["timestamp"].dt.month
    future["is_weekend"]   = (future["day_of_week"] >= 5).astype(int)
    future["day_of_year"]  = future["timestamp"].dt.dayofyear
    future["week_of_year"] = future["timestamp"].dt.isocalendar().week.astype(int)
    future["season_code"]  = future["month"].map(
        {12: 0, 1: 0, 2: 0, 3: 1, 4: 1, 5: 1,
         6: 2, 7: 2, 8: 2, 9: 2, 10: 3, 11: 3}
    ).fillna(0).astype(int)

    # Carry forward rolling averages and lags from the last available rows
    tail = df.tail(7)
    for col in ["outdoor_temp_c", "indoor_temp_c", "humidity_pct",
                 "occupancy", "operating_hours", "equipment_load_kw",
                 "hvac_kwh", "cdd", "hdd"]:
        if col in df.columns:
            future[col] = tail[col].mean()

    if "electricity_kwh" in df.columns:
        future["elec_lag1"]   = df["electricity_kwh"].iloc[-1]
        future["elec_lag7"]   = df["electricity_kwh"].iloc[-7] if len(df) >= 7 else df["electricity_kwh"].mean()
        future["elec_7d_avg"] = df["electricity_kwh"].tail(7).mean()

    if "water_kl" in df.columns:
        future["water_lag1"]  = df["water_kl"].iloc[-1]
        future["water_7d_avg"] = df["water_kl"].tail(7).mean()

    return future
