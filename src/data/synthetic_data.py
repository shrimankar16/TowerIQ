"""
TowerIQ — Synthetic Data Generator
Generates realistic 12-month daily commercial tower data for demonstration.

All data produced here is SYNTHETIC and is clearly labeled as such.
It must not be presented as actual building measurements.
"""

import logging
import os
from datetime import datetime, timedelta

import numpy as np
import pandas as pd

from src.utils.config import DEMO_DATA_DIR, SYNTHETIC_BUILDING
from src.utils.helpers import ensure_dir

logger = logging.getLogger(__name__)

# Reproducible seed
RNG_SEED = 42
_rng = np.random.default_rng(RNG_SEED)

# ---------------------------------------------------------------------------
# Public entry point
# ---------------------------------------------------------------------------

def generate_synthetic_dataset(
    days: int = 365,
    end_date: str | None = None,
    save: bool = True,
) -> pd.DataFrame:
    """
    Generate *days* rows of daily synthetic building data.

    Parameters
    ----------
    days:      Number of daily records to generate (default 365).
    end_date:  ISO date string for the last day. Defaults to 2024-12-31.
    save:      If True, writes the CSV to data/demo/synthetic_demo.csv.

    Returns
    -------
    pd.DataFrame with standardised column schema.
    """
    logger.info("Generating %d days of synthetic building data …", days)

    if end_date is None:
        end_date = "2024-12-31"

    end_dt = pd.Timestamp(end_date)
    start_dt = end_dt - pd.Timedelta(days=days - 1)
    dates = pd.date_range(start=start_dt, end=end_dt, freq="D")

    n = len(dates)
    df = pd.DataFrame({"timestamp": dates})

    # Time-based features
    df["hour"]        = 12                                   # daily midpoint
    df["day"]         = df["timestamp"].dt.day
    df["day_of_week"] = df["timestamp"].dt.dayofweek         # 0=Mon
    df["month"]       = df["timestamp"].dt.month
    df["week"]        = df["timestamp"].dt.isocalendar().week.astype(int)
    df["is_weekend"]  = (df["day_of_week"] >= 5).astype(int)

    # Season index (0=Winter, 1=Summer, 2=Monsoon, 3=Post-Monsoon)
    season_map = {12: 0, 1: 0, 2: 0, 3: 1, 4: 1, 5: 1,
                  6: 2, 7: 2, 8: 2, 9: 2, 10: 3, 11: 3}
    df["season"] = df["month"].map(season_map)

    # ------------------------------------------------------------------
    # Outdoor temperature — seasonal curve + noise
    # ------------------------------------------------------------------
    t = np.linspace(0, 2 * np.pi, n)
    # Peaks ~May, troughs ~January; India-inspired range 14–42 °C
    base_temp = 28 + 14 * np.sin(t - np.pi / 2)
    df["outdoor_temp_c"] = base_temp + _rng.normal(0, 2.5, n)
    df["outdoor_temp_c"] = df["outdoor_temp_c"].clip(10, 48).round(1)

    # ------------------------------------------------------------------
    # Humidity
    # ------------------------------------------------------------------
    # Higher in monsoon months (Jun–Sep)
    is_monsoon = df["month"].isin([6, 7, 8, 9]).astype(float)
    base_hum = 55 + 25 * is_monsoon
    df["humidity_pct"] = (base_hum + _rng.normal(0, 8, n)).clip(20, 98).round(1)

    # ------------------------------------------------------------------
    # Occupancy  (0–2500 people)
    # ------------------------------------------------------------------
    weekday_occ = 2000 + _rng.normal(0, 150, n)
    weekend_occ = 400  + _rng.normal(0, 80,  n)
    df["occupancy"] = np.where(df["is_weekend"], weekend_occ, weekday_occ)
    df["occupancy"] = df["occupancy"].clip(0, SYNTHETIC_BUILDING["peak_occupancy"]).round().astype(int)

    # ------------------------------------------------------------------
    # Operating hours
    # ------------------------------------------------------------------
    df["operating_hours"] = np.where(df["is_weekend"], 8, 12)
    df["operating_hours"] += _rng.normal(0, 0.5, n)
    df["operating_hours"] = df["operating_hours"].clip(0, 24).round(1)

    # ------------------------------------------------------------------
    # HVAC energy (kWh/day)  — temperature and occupancy driven
    # ------------------------------------------------------------------
    temp_drive  = np.maximum(df["outdoor_temp_c"] - 24, 0)       # cooling drive
    winter_heat = np.maximum(18 - df["outdoor_temp_c"], 0)        # heating drive
    hvac_base   = 3000
    hvac_occ    = df["occupancy"] * 0.8
    hvac_temp   = temp_drive * 120 + winter_heat * 90
    hvac_noise  = _rng.normal(0, 200, n)
    df["hvac_kwh"] = (hvac_base + hvac_occ + hvac_temp + hvac_noise).clip(0)

    # Gradual equipment degradation over year (last 3 months +8 %)
    decay_mask = dates >= (end_dt - pd.Timedelta(days=90))
    df.loc[decay_mask, "hvac_kwh"] *= 1.08

    # ------------------------------------------------------------------
    # HVAC operating hours
    # ------------------------------------------------------------------
    df["hvac_hours"] = df["operating_hours"] + df["outdoor_temp_c"] * 0.1 + \
                        _rng.normal(0, 0.5, n)
    df["hvac_hours"] = df["hvac_hours"].clip(0, 24).round(1)

    # ------------------------------------------------------------------
    # Indoor temperature
    # ------------------------------------------------------------------
    df["indoor_temp_c"] = (22 + 0.15 * (df["outdoor_temp_c"] - 25) +
                            _rng.normal(0, 0.8, n)).clip(18, 30).round(1)

    # ------------------------------------------------------------------
    # Equipment load (kW)
    # ------------------------------------------------------------------
    eq_base = 500 + df["occupancy"] * 0.1
    df["equipment_load_kw"] = (eq_base + _rng.normal(0, 50, n)).clip(100, 1500).round(1)

    # ------------------------------------------------------------------
    # Total electricity (kWh/day)  — HVAC + lighting + equipment + other
    # ------------------------------------------------------------------
    lighting = 800 + 200 * (1 - df["is_weekend"]) + _rng.normal(0, 60, n)
    elevators = 300 + df["occupancy"] * 0.05 + _rng.normal(0, 30, n)
    other     = 400 + _rng.normal(0, 80, n)
    df["electricity_kwh"] = (df["hvac_kwh"] + lighting + elevators + other +
                              df["equipment_load_kw"] * df["operating_hours"] * 0.4)
    df["electricity_kwh"] = df["electricity_kwh"].clip(0).round(1)

    # ------------------------------------------------------------------
    # Peak demand (kVA)
    # ------------------------------------------------------------------
    df["peak_demand_kva"] = (df["electricity_kwh"] / df["operating_hours"].clip(1) * 1.3 +
                              _rng.normal(0, 50, n)).clip(0).round(1)

    # ------------------------------------------------------------------
    # Water consumption (KL/day)
    # ------------------------------------------------------------------
    water_base  = df["occupancy"] * 0.08           # ~80 L/person/day
    water_irr   = np.where(df["is_weekend"], 20, 5) # irrigation on weekends
    water_noise = _rng.normal(0, 15, n)
    df["water_kl"] = (water_base + water_irr + water_noise).clip(0).round(1)

    # ------------------------------------------------------------------
    # Tariffs
    # ------------------------------------------------------------------
    df["electricity_tariff"] = 8.5    # INR/kWh
    df["water_tariff"]        = 45.0  # INR/KL

    # ------------------------------------------------------------------
    # Inject artificial anomalies (~5 %)
    # ------------------------------------------------------------------
    df = _inject_anomalies(df, n)

    # ------------------------------------------------------------------
    # Sort and tag
    # ------------------------------------------------------------------
    df = df.sort_values("timestamp").reset_index(drop=True)
    df["data_source"] = "SYNTHETIC_DEMO"

    logger.info("Synthetic dataset generated: %d rows × %d columns.", len(df), len(df.columns))

    if save:
        ensure_dir(DEMO_DATA_DIR)
        path = os.path.join(DEMO_DATA_DIR, "synthetic_demo.csv")
        df.to_csv(path, index=False)
        logger.info("Saved synthetic data → %s", path)

    return df


# ---------------------------------------------------------------------------
# Anomaly injection
# ---------------------------------------------------------------------------

def _inject_anomalies(df: pd.DataFrame, n: int) -> pd.DataFrame:
    """Inject ~5 % artificially anomalous rows into the dataset."""
    rng = np.random.default_rng(RNG_SEED + 7)
    n_anomalies = max(1, int(n * 0.05))
    idx = rng.choice(n, size=n_anomalies, replace=False)

    # Electricity spikes
    half = n_anomalies // 2
    df.loc[idx[:half], "electricity_kwh"] *= rng.uniform(1.8, 3.0, half)

    # Water spikes
    df.loc[idx[half:], "water_kl"] *= rng.uniform(2.0, 4.0, n_anomalies - half)

    # A few HVAC anomalies — night-time overconsumption
    hvac_idx = rng.choice(n, size=max(1, int(n * 0.02)), replace=False)
    df.loc[hvac_idx, "hvac_kwh"] *= rng.uniform(1.5, 2.5, len(hvac_idx))

    # Very occasional zero readings (sensor failure simulation)
    zero_idx = rng.choice(n, size=3, replace=False)
    df.loc[zero_idx, "water_kl"] = 0.0

    return df


# ---------------------------------------------------------------------------
# Sample template generator
# ---------------------------------------------------------------------------

def generate_sample_template() -> pd.DataFrame:
    """Return a minimal 7-row template DataFrame with correct column schema."""
    dates = pd.date_range("2024-01-01", periods=7, freq="D")
    tpl = pd.DataFrame({
        "timestamp":        dates.strftime("%Y-%m-%d"),
        "electricity_kwh":  [12500, 13200, 11800, 12100, 10200, 8500, 9100],
        "water_kl":         [185, 195, 178, 182, 155, 92, 98],
        "hvac_kwh":         [5200, 5500, 4900, 5100, 4300, 3100, 3400],
        "hvac_hours":       [12, 12, 12, 12, 12, 8, 8],
        "indoor_temp_c":    [23, 23, 23, 23, 23, 24, 24],
        "outdoor_temp_c":   [32, 34, 31, 33, 29, 28, 30],
        "humidity_pct":     [60, 65, 58, 62, 55, 68, 70],
        "occupancy":        [2200, 2300, 2100, 2250, 1800, 350, 400],
        "operating_hours":  [12, 12, 12, 12, 12, 8, 8],
        "equipment_load_kw":[620, 640, 590, 610, 540, 180, 200],
        "peak_demand_kva":  [1850, 1920, 1780, 1840, 1620, 980, 1050],
        "electricity_tariff":[8.5]*7,
        "water_tariff":     [45.0]*7,
    })
    return tpl


if __name__ == "__main__":
    import logging
    logging.basicConfig(level=logging.INFO)
    df = generate_synthetic_dataset(days=365, save=True)
    print(df.head())
    print(df.describe())
