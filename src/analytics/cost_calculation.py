"""
TowerIQ — Cost and Savings Calculation
Transparent financial analysis with explicit assumptions.
"""

import logging
from dataclasses import dataclass
from typing import Dict, List, Optional

import numpy as np
import pandas as pd

logger = logging.getLogger(__name__)


@dataclass
class CostSummary:
    total_electricity_cost: float
    total_water_cost: float
    total_resource_cost: float
    avg_monthly_electricity_cost: float
    avg_monthly_water_cost: float
    avg_monthly_total_cost: float
    excess_electricity_kwh: float
    excess_electricity_cost: float
    avoidable_annual_cost: float
    demand_charge_estimate: float
    cost_breakdown: Dict[str, float]      # category → annual cost


@dataclass
class SavingsEstimate:
    recommendation_title: str
    category: str
    baseline_consumption: float
    reduction_pct: float
    reducible_consumption: float
    unit: str
    tariff: float
    annual_saving: float
    monthly_saving: float
    formula: str
    assumptions: str
    confidence: str


def compute_cost_summary(
    df: pd.DataFrame,
    electricity_tariff: float = 8.5,
    water_tariff: float = 45.0,
    demand_charge_per_kva: float = 350.0,
) -> CostSummary:
    """Compute complete cost summary."""
    if len(df) == 0:
        return _empty_cost()

    n_months = max(1, _count_months(df))

    # Electricity
    total_elec_kwh = float(df["electricity_kwh"].sum()) if "electricity_kwh" in df.columns else 0.0
    elec_cost = total_elec_kwh * electricity_tariff

    # Water
    total_water_kl = float(df["water_kl"].sum()) if "water_kl" in df.columns else 0.0
    water_cost = total_water_kl * water_tariff

    # Demand charge (monthly × peak)
    if "peak_demand_kva" in df.columns:
        avg_peak = float(df["peak_demand_kva"].mean())
        demand_charge = avg_peak * demand_charge_per_kva * n_months
    else:
        demand_charge = 0.0

    total_cost = elec_cost + water_cost + demand_charge

    # Excess electricity: consumption > 1.2× rolling 30d average
    excess_kwh = 0.0
    if "electricity_kwh" in df.columns:
        rolling_avg = df["electricity_kwh"].rolling(30, min_periods=1).mean()
        excess_series = (df["electricity_kwh"] - rolling_avg * 1.2).clip(lower=0)
        excess_kwh = float(excess_series.sum())
    excess_cost = excess_kwh * electricity_tariff

    # Avoidable: 15% reduction opportunity assumption
    avoidable_annual = total_cost / n_months * 12 * 0.15

    # Breakdown
    breakdown = {
        "Electricity energy charges": round(elec_cost, 0),
        "Water charges":              round(water_cost, 0),
        "Demand charges":             round(demand_charge, 0),
    }

    return CostSummary(
        total_electricity_cost=round(elec_cost, 0),
        total_water_cost=round(water_cost, 0),
        total_resource_cost=round(total_cost, 0),
        avg_monthly_electricity_cost=round(elec_cost / n_months, 0),
        avg_monthly_water_cost=round(water_cost / n_months, 0),
        avg_monthly_total_cost=round(total_cost / n_months, 0),
        excess_electricity_kwh=round(excess_kwh, 1),
        excess_electricity_cost=round(excess_cost, 0),
        avoidable_annual_cost=round(avoidable_annual, 0),
        demand_charge_estimate=round(demand_charge, 0),
        cost_breakdown=breakdown,
    )


def estimate_savings(
    baseline_consumption: float,
    reduction_pct: float,
    unit: str,
    tariff: float,
    days_per_year: int,
    recommendation_title: str,
    category: str,
    confidence: str = "Medium",
    assumptions: str = "",
) -> SavingsEstimate:
    """
    Compute estimated savings for a recommendation.

    Parameters
    ----------
    baseline_consumption:  Average daily consumption (kWh or KL).
    reduction_pct:         Expected reduction as a fraction (0–1).
    unit:                  "kWh" or "KL".
    tariff:                Cost per unit.
    days_per_year:         Number of applicable days per year.
    """
    reducible = baseline_consumption * reduction_pct
    annual_saving = reducible * tariff * days_per_year
    monthly_saving = annual_saving / 12

    formula = (
        f"Daily baseline: {baseline_consumption:.1f} {unit} × "
        f"{reduction_pct*100:.0f}% reduction × ₹{tariff}/unit × {days_per_year} days/year "
        f"= ₹{annual_saving:,.0f}/year"
    )

    if not assumptions:
        assumptions = (
            f"Assumes {reduction_pct*100:.0f}% reduction is achievable through the recommended action. "
            "Actual savings will depend on implementation quality, occupant behaviour, "
            "and equipment condition. These are estimated potential savings, not guaranteed outcomes."
        )

    return SavingsEstimate(
        recommendation_title=recommendation_title,
        category=category,
        baseline_consumption=round(baseline_consumption, 2),
        reduction_pct=reduction_pct,
        reducible_consumption=round(reducible, 2),
        unit=unit,
        tariff=tariff,
        annual_saving=round(annual_saving, 0),
        monthly_saving=round(monthly_saving, 0),
        formula=formula,
        assumptions=assumptions,
        confidence=confidence,
    )


def _count_months(df: pd.DataFrame) -> int:
    if "timestamp" not in df.columns:
        return 1
    ts = pd.to_datetime(df["timestamp"])
    return max(1, int((ts.max() - ts.min()).days / 30.44) + 1)


def _empty_cost() -> CostSummary:
    return CostSummary(
        total_electricity_cost=0, total_water_cost=0, total_resource_cost=0,
        avg_monthly_electricity_cost=0, avg_monthly_water_cost=0,
        avg_monthly_total_cost=0, excess_electricity_kwh=0,
        excess_electricity_cost=0, avoidable_annual_cost=0,
        demand_charge_estimate=0, cost_breakdown={},
    )
