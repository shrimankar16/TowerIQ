"""
TowerIQ — Energy Analytics
Computes all energy KPIs, trends, and comparisons from the processed DataFrame.
"""

import logging
from dataclasses import dataclass, field
from typing import Dict, List, Optional

import numpy as np
import pandas as pd

logger = logging.getLogger(__name__)


@dataclass
class EnergyAnalytics:
    total_kwh: float
    avg_daily_kwh: float
    avg_monthly_kwh: float
    peak_demand_kva: float
    min_daily_kwh: float
    max_daily_kwh: float
    weekday_avg: float
    weekend_avg: float
    weekday_weekend_ratio: float
    monthly_summary: pd.DataFrame
    daily_trend: pd.DataFrame
    hourly_profile: Optional[pd.DataFrame]
    weekday_profile: pd.DataFrame
    top_consumption_days: pd.DataFrame
    period_comparison: Optional[Dict]
    hvac_pct: float
    energy_intensity_per_sqft: float
    energy_per_occupant: float
    estimated_cost: float


def compute_energy_analytics(
    df: pd.DataFrame,
    electricity_tariff: float = 8.5,
    building_area_sqft: float = 400_000,
) -> EnergyAnalytics:
    """Compute energy analytics from a preprocessed DataFrame."""

    if "electricity_kwh" not in df.columns or len(df) == 0:
        return _empty_analytics()

    df = df.copy()
    df["timestamp"] = pd.to_datetime(df["timestamp"])

    total = float(df["electricity_kwh"].sum())
    n_days = max((df["timestamp"].max() - df["timestamp"].min()).days + 1, 1)
    avg_daily = total / n_days
    avg_monthly = avg_daily * 30.44

    peak_demand = float(df["peak_demand_kva"].max()) if "peak_demand_kva" in df.columns else 0.0
    min_daily = float(df["electricity_kwh"].min())
    max_daily = float(df["electricity_kwh"].max())

    # Weekday / weekend
    if "is_weekend" in df.columns:
        wd = df[df["is_weekend"] == 0]["electricity_kwh"]
        we = df[df["is_weekend"] == 1]["electricity_kwh"]
        weekday_avg = float(wd.mean()) if len(wd) else 0.0
        weekend_avg = float(we.mean()) if len(we) else 0.0
    else:
        weekday_avg = weekend_avg = avg_daily

    ww_ratio = weekday_avg / weekend_avg if weekend_avg > 0 else 1.0

    # Monthly summary
    df["year_month"] = df["timestamp"].dt.to_period("M")
    monthly = (
        df.groupby("year_month")["electricity_kwh"]
        .agg(total_kwh="sum", avg_daily="mean", peak="max", days="count")
        .reset_index()
    )
    monthly["year_month"] = monthly["year_month"].astype(str)

    # Daily trend
    daily = df[["timestamp", "electricity_kwh"]].copy()

    # Hourly profile (if hour column is meaningful, i.e. not all 12)
    hourly_profile = None
    if "hour" in df.columns and df["hour"].nunique() > 1:
        hourly_profile = (
            df.groupby("hour")["electricity_kwh"]
            .mean()
            .reset_index()
            .rename(columns={"electricity_kwh": "avg_kwh"})
        )

    # Weekday profile
    weekday_profile = (
        df.groupby("day_of_week")["electricity_kwh"]
        .mean()
        .reset_index()
        .rename(columns={"electricity_kwh": "avg_kwh"})
    ) if "day_of_week" in df.columns else pd.DataFrame()

    # Top 10 consumption days
    top_days = df.nlargest(10, "electricity_kwh")[["timestamp", "electricity_kwh"]].copy()

    # Period comparison (last 30d vs previous 30d)
    period_comp = _period_comparison(df, "electricity_kwh")

    # HVAC share
    hvac_pct = 0.0
    if "hvac_kwh" in df.columns and total > 0:
        hvac_pct = float(df["hvac_kwh"].sum() / total * 100)

    # Intensity
    intensity = avg_daily / building_area_sqft * 1000 if building_area_sqft > 0 else 0.0

    # Per occupant
    if "occupancy" in df.columns:
        avg_occ = float(df["occupancy"].replace(0, np.nan).mean())
        energy_per_occ = avg_daily / avg_occ if avg_occ and avg_occ > 0 else 0.0
    else:
        energy_per_occ = 0.0

    estimated_cost = total * electricity_tariff

    return EnergyAnalytics(
        total_kwh=round(total, 1),
        avg_daily_kwh=round(avg_daily, 1),
        avg_monthly_kwh=round(avg_monthly, 1),
        peak_demand_kva=round(peak_demand, 1),
        min_daily_kwh=round(min_daily, 1),
        max_daily_kwh=round(max_daily, 1),
        weekday_avg=round(weekday_avg, 1),
        weekend_avg=round(weekend_avg, 1),
        weekday_weekend_ratio=round(ww_ratio, 2),
        monthly_summary=monthly,
        daily_trend=daily,
        hourly_profile=hourly_profile,
        weekday_profile=weekday_profile,
        top_consumption_days=top_days,
        period_comparison=period_comp,
        hvac_pct=round(hvac_pct, 1),
        energy_intensity_per_sqft=round(intensity, 4),
        energy_per_occupant=round(energy_per_occ, 2),
        estimated_cost=round(estimated_cost, 0),
    )


def _period_comparison(df: pd.DataFrame, col: str) -> Optional[Dict]:
    """Compare last 30 days vs previous 30 days."""
    if len(df) < 60:
        return None
    latest = df["timestamp"].max()
    last30  = df[df["timestamp"] > latest - pd.Timedelta(days=30)][col].sum()
    prev30  = df[(df["timestamp"] > latest - pd.Timedelta(days=60)) &
                  (df["timestamp"] <= latest - pd.Timedelta(days=30))][col].sum()
    if prev30 == 0:
        return None
    change_pct = (last30 - prev30) / prev30 * 100
    return {
        "current_period": round(last30, 1),
        "previous_period": round(prev30, 1),
        "change_pct": round(change_pct, 1),
    }


def _empty_analytics() -> EnergyAnalytics:
    return EnergyAnalytics(
        total_kwh=0, avg_daily_kwh=0, avg_monthly_kwh=0, peak_demand_kva=0,
        min_daily_kwh=0, max_daily_kwh=0, weekday_avg=0, weekend_avg=0,
        weekday_weekend_ratio=1, monthly_summary=pd.DataFrame(),
        daily_trend=pd.DataFrame(), hourly_profile=None,
        weekday_profile=pd.DataFrame(), top_consumption_days=pd.DataFrame(),
        period_comparison=None, hvac_pct=0, energy_intensity_per_sqft=0,
        energy_per_occupant=0, estimated_cost=0,
    )
