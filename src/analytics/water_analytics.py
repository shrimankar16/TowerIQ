"""
TowerIQ — Water Analytics
Computes water consumption KPIs, trends, potential leak indicators.
"""

import logging
from dataclasses import dataclass
from typing import Dict, List, Optional

import numpy as np
import pandas as pd

logger = logging.getLogger(__name__)


@dataclass
class WaterAnalytics:
    total_kl: float
    avg_daily_kl: float
    avg_monthly_kl: float
    max_daily_kl: float
    min_daily_kl: float
    weekday_avg: float
    weekend_avg: float
    per_occupant_avg: float
    monthly_summary: pd.DataFrame
    daily_trend: pd.DataFrame
    weekday_profile: pd.DataFrame
    high_usage_days: pd.DataFrame
    overnight_usage_days: int
    potential_leak_days: int
    estimated_cost: float
    period_comparison: Optional[Dict]
    zero_reading_days: int


def compute_water_analytics(
    df: pd.DataFrame,
    water_tariff: float = 45.0,
) -> WaterAnalytics:
    """Compute water analytics."""
    if "water_kl" not in df.columns or len(df) == 0:
        return _empty()

    df = df.copy()
    df["timestamp"] = pd.to_datetime(df["timestamp"])

    total = float(df["water_kl"].sum())
    n_days = max((df["timestamp"].max() - df["timestamp"].min()).days + 1, 1)
    avg_daily = total / n_days
    avg_monthly = avg_daily * 30.44

    max_daily = float(df["water_kl"].max())
    min_daily = float(df["water_kl"].min())
    zero_days = int((df["water_kl"] == 0).sum())

    # Weekday / weekend
    if "is_weekend" in df.columns:
        wd = df[df["is_weekend"] == 0]["water_kl"]
        we = df[df["is_weekend"] == 1]["water_kl"]
        weekday_avg = float(wd.mean()) if len(wd) else 0.0
        weekend_avg = float(we.mean()) if len(we) else 0.0
    else:
        weekday_avg = weekend_avg = avg_daily

    # Per occupant
    per_occ = 0.0
    if "occupancy" in df.columns:
        avg_occ = float(df["occupancy"].replace(0, np.nan).mean())
        if avg_occ and avg_occ > 0:
            per_occ = avg_daily / avg_occ

    # Monthly summary
    df["year_month"] = df["timestamp"].dt.to_period("M")
    monthly = (
        df.groupby("year_month")["water_kl"]
        .agg(total_kl="sum", avg_daily="mean", peak="max")
        .reset_index()
    )
    monthly["year_month"] = monthly["year_month"].astype(str)

    # Daily trend
    daily = df[["timestamp", "water_kl"]].copy()

    # Weekday profile
    weekday_profile = pd.DataFrame()
    if "day_of_week" in df.columns:
        weekday_profile = (
            df.groupby("day_of_week")["water_kl"]
            .mean()
            .reset_index()
            .rename(columns={"water_kl": "avg_kl"})
        )

    # High usage days (> 1.5× median)
    median_kl = df["water_kl"].median()
    high_days = df[df["water_kl"] > median_kl * 1.5][["timestamp", "water_kl"]].head(10)

    # Potential leak indicator: unusually high usage on weekend nights
    # Proxy: weekend days where water > 1.5× median and occupancy < 25th pct
    leak_days = 0
    if "is_weekend" in df.columns and "occupancy" in df.columns:
        low_occ_thresh = df["occupancy"].quantile(0.25)
        leak_mask = (
            (df["is_weekend"] == 1) &
            (df["water_kl"] > median_kl * 1.5) &
            (df["occupancy"] < low_occ_thresh)
        )
        leak_days = int(leak_mask.sum())

    # Overnight usage proxy: same as leak but just high weekday night
    overnight_days = int((df["water_kl"] > median_kl * 1.8).sum())

    period_comp = _period_comparison(df)
    estimated_cost = total * water_tariff

    return WaterAnalytics(
        total_kl=round(total, 1),
        avg_daily_kl=round(avg_daily, 1),
        avg_monthly_kl=round(avg_monthly, 1),
        max_daily_kl=round(max_daily, 1),
        min_daily_kl=round(min_daily, 1),
        weekday_avg=round(weekday_avg, 1),
        weekend_avg=round(weekend_avg, 1),
        per_occupant_avg=round(per_occ, 4),
        monthly_summary=monthly,
        daily_trend=daily,
        weekday_profile=weekday_profile,
        high_usage_days=high_days,
        overnight_usage_days=overnight_days,
        potential_leak_days=leak_days,
        estimated_cost=round(estimated_cost, 0),
        period_comparison=period_comp,
        zero_reading_days=zero_days,
    )


def _period_comparison(df: pd.DataFrame) -> Optional[Dict]:
    if len(df) < 60:
        return None
    latest = df["timestamp"].max()
    last30 = df[df["timestamp"] > latest - pd.Timedelta(days=30)]["water_kl"].sum()
    prev30 = df[
        (df["timestamp"] > latest - pd.Timedelta(days=60)) &
        (df["timestamp"] <= latest - pd.Timedelta(days=30))
    ]["water_kl"].sum()
    if prev30 == 0:
        return None
    return {
        "current_period": round(last30, 1),
        "previous_period": round(prev30, 1),
        "change_pct": round((last30 - prev30) / prev30 * 100, 1),
    }


def _empty() -> WaterAnalytics:
    return WaterAnalytics(
        total_kl=0, avg_daily_kl=0, avg_monthly_kl=0, max_daily_kl=0, min_daily_kl=0,
        weekday_avg=0, weekend_avg=0, per_occupant_avg=0,
        monthly_summary=pd.DataFrame(), daily_trend=pd.DataFrame(),
        weekday_profile=pd.DataFrame(), high_usage_days=pd.DataFrame(),
        overnight_usage_days=0, potential_leak_days=0, estimated_cost=0,
        period_comparison=None, zero_reading_days=0,
    )
