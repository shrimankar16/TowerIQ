"""
TowerIQ — HVAC Analytics
Analyses HVAC energy usage, runtime, temperature correlation, after-hours use.
"""

import logging
from dataclasses import dataclass
from typing import Dict, List, Optional

import numpy as np
import pandas as pd

logger = logging.getLogger(__name__)


@dataclass
class HVACAnalytics:
    total_hvac_kwh: float
    avg_daily_hvac_kwh: float
    hvac_share_pct: float
    avg_indoor_temp: float
    avg_outdoor_temp: float
    avg_hvac_hours: float
    after_hours_days: int
    high_consumption_days: int
    temp_correlation: float
    monthly_summary: pd.DataFrame
    daily_trend: pd.DataFrame
    hvac_vs_temp: pd.DataFrame
    hvac_vs_occupancy: pd.DataFrame
    after_hours_df: pd.DataFrame
    efficiency_flags: List[str]


def compute_hvac_analytics(df: pd.DataFrame) -> HVACAnalytics:
    """Compute HVAC analytics."""
    if "hvac_kwh" not in df.columns or len(df) == 0:
        return _empty()

    df = df.copy()
    df["timestamp"] = pd.to_datetime(df["timestamp"])

    total_hvac = float(df["hvac_kwh"].sum())
    n_days = max((df["timestamp"].max() - df["timestamp"].min()).days + 1, 1)
    avg_daily = total_hvac / n_days

    # Share of total electricity
    hvac_share = 0.0
    if "electricity_kwh" in df.columns:
        total_elec = float(df["electricity_kwh"].sum())
        hvac_share = total_hvac / total_elec * 100 if total_elec > 0 else 0.0

    avg_indoor = float(df["indoor_temp_c"].mean()) if "indoor_temp_c" in df.columns else 0.0
    avg_outdoor = float(df["outdoor_temp_c"].mean()) if "outdoor_temp_c" in df.columns else 0.0
    avg_hours = float(df["hvac_hours"].mean()) if "hvac_hours" in df.columns else 0.0

    # After-hours detection: HVAC hours > operating hours
    after_hours_days = 0
    after_hours_df = pd.DataFrame()
    if "hvac_hours" in df.columns and "operating_hours" in df.columns:
        mask = df["hvac_hours"] > df["operating_hours"] + 1
        after_hours_days = int(mask.sum())
        after_hours_df = df[mask][["timestamp", "hvac_kwh", "hvac_hours", "operating_hours"]].head(20)

    # High consumption days (> median × 1.5)
    median_hvac = df["hvac_kwh"].median()
    high_cons = int((df["hvac_kwh"] > median_hvac * 1.5).sum())

    # Temperature correlation
    temp_corr = 0.0
    if "outdoor_temp_c" in df.columns:
        try:
            temp_corr = float(df[["hvac_kwh", "outdoor_temp_c"]].dropna().corr().iloc[0, 1])
        except Exception:
            pass

    # Monthly summary
    df["year_month"] = df["timestamp"].dt.to_period("M")
    monthly = (
        df.groupby("year_month")["hvac_kwh"]
        .agg(total_kwh="sum", avg_daily="mean")
        .reset_index()
    )
    monthly["year_month"] = monthly["year_month"].astype(str)

    # Daily trend
    daily = df[["timestamp", "hvac_kwh"]].copy()
    if "outdoor_temp_c" in df.columns:
        daily["outdoor_temp_c"] = df["outdoor_temp_c"].values

    # HVAC vs temp (scatter data)
    hvac_vs_temp = pd.DataFrame()
    if "outdoor_temp_c" in df.columns:
        hvac_vs_temp = df[["outdoor_temp_c", "hvac_kwh"]].dropna()

    # HVAC vs occupancy
    hvac_vs_occ = pd.DataFrame()
    if "occupancy" in df.columns:
        hvac_vs_occ = df[["occupancy", "hvac_kwh"]].dropna()

    # Efficiency flags
    flags = _compute_efficiency_flags(df, hvac_share, after_hours_days, avg_hours, temp_corr)

    return HVACAnalytics(
        total_hvac_kwh=round(total_hvac, 1),
        avg_daily_hvac_kwh=round(avg_daily, 1),
        hvac_share_pct=round(hvac_share, 1),
        avg_indoor_temp=round(avg_indoor, 1),
        avg_outdoor_temp=round(avg_outdoor, 1),
        avg_hvac_hours=round(avg_hours, 1),
        after_hours_days=after_hours_days,
        high_consumption_days=high_cons,
        temp_correlation=round(temp_corr, 3),
        monthly_summary=monthly,
        daily_trend=daily,
        hvac_vs_temp=hvac_vs_temp,
        hvac_vs_occupancy=hvac_vs_occ,
        after_hours_df=after_hours_df,
        efficiency_flags=flags,
    )


def _compute_efficiency_flags(df, hvac_share, after_hours_days, avg_hours, temp_corr) -> List[str]:
    flags = []
    if hvac_share > 50:
        flags.append(f"HVAC accounts for {hvac_share:.1f}% of electricity — above 50% benchmark.")
    if after_hours_days > 10:
        flags.append(f"HVAC ran after operating hours on {after_hours_days} days.")
    if avg_hours > 14:
        flags.append(f"Average HVAC runtime ({avg_hours:.1f} h/day) is high.")
    if temp_corr < 0.3 and "outdoor_temp_c" in df.columns:
        flags.append("Low correlation between outdoor temperature and HVAC usage — investigate scheduling.")
    if "indoor_temp_c" in df.columns:
        too_cool = int((df["indoor_temp_c"] < 20).sum())
        if too_cool > 5:
            flags.append(f"Indoor temperature below 20°C on {too_cool} days — possible over-cooling.")
    return flags


def _empty() -> HVACAnalytics:
    return HVACAnalytics(
        total_hvac_kwh=0, avg_daily_hvac_kwh=0, hvac_share_pct=0,
        avg_indoor_temp=0, avg_outdoor_temp=0, avg_hvac_hours=0,
        after_hours_days=0, high_consumption_days=0, temp_correlation=0,
        monthly_summary=pd.DataFrame(), daily_trend=pd.DataFrame(),
        hvac_vs_temp=pd.DataFrame(), hvac_vs_occupancy=pd.DataFrame(),
        after_hours_df=pd.DataFrame(), efficiency_flags=[],
    )
