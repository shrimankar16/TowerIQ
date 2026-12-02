"""
TowerIQ — Recommendation Engine
Evaluates building data against rules, ML findings, and anomaly results
to generate prioritised, explainable recommendations with savings estimates.
"""

import logging
from dataclasses import dataclass, field
from typing import Any, Dict, List, Optional

import numpy as np
import pandas as pd

from src.recommendations.recommendation_rules import RECOMMENDATION_TEMPLATES, RecommendationTemplate
from src.analytics.cost_calculation import estimate_savings, SavingsEstimate
from src.utils.config import DEFAULT_ELECTRICITY_TARIFF, DEFAULT_WATER_TARIFF

logger = logging.getLogger(__name__)


# ---------------------------------------------------------------------------
# Result dataclass
# ---------------------------------------------------------------------------

@dataclass
class Recommendation:
    id: str
    title: str
    category: str
    priority: str
    horizon: str
    implementation_difficulty: str
    problem_identified: str
    supporting_evidence: str
    recommendation: str
    expected_impact: str
    confidence: str
    annual_saving: float
    monthly_saving: float
    savings_formula: str
    savings_assumptions: str
    rank_score: float


# ---------------------------------------------------------------------------
# Main engine
# ---------------------------------------------------------------------------

def generate_recommendations(
    df: pd.DataFrame,
    anomaly_result: Any,
    energy_analytics: Any,
    water_analytics: Any,
    hvac_analytics: Any,
    efficiency_score: Any,
    electricity_tariff: float = DEFAULT_ELECTRICITY_TARIFF,
    water_tariff: float = DEFAULT_WATER_TARIFF,
) -> List[Recommendation]:
    """
    Generate recommendations by evaluating building data against rule templates.

    Returns a ranked list of Recommendation objects.
    """
    recs: List[Recommendation] = []
    context = _build_context(df, anomaly_result, energy_analytics,
                              water_analytics, hvac_analytics, efficiency_score)

    for template in RECOMMENDATION_TEMPLATES:
        triggered, evidence = _evaluate_trigger(template, context)
        if not triggered:
            continue

        # Compute savings
        unit = template.applicable_unit
        tariff = electricity_tariff if unit == "kWh" else water_tariff
        baseline = _get_baseline(template, context, df)

        savings = estimate_savings(
            baseline_consumption=baseline,
            reduction_pct=template.baseline_reduction_pct,
            unit=unit,
            tariff=tariff,
            days_per_year=template.applicable_days,
            recommendation_title=template.title,
            category=template.category,
            confidence=template.confidence,
        )

        rank = _compute_rank(template, savings, context)

        recs.append(Recommendation(
            id=template.id,
            title=template.title,
            category=template.category,
            priority=template.priority,
            horizon=template.horizon,
            implementation_difficulty=template.implementation_difficulty,
            problem_identified=template.problem_description,
            supporting_evidence=evidence,
            recommendation=template.recommendation_text,
            expected_impact=template.expected_impact,
            confidence=template.confidence,
            annual_saving=savings.annual_saving,
            monthly_saving=savings.monthly_saving,
            savings_formula=savings.formula,
            savings_assumptions=savings.assumptions,
            rank_score=rank,
        ))

    # Sort by rank (highest first)
    recs.sort(key=lambda r: r.rank_score, reverse=True)
    logger.info("Generated %d recommendations.", len(recs))
    return recs


# ---------------------------------------------------------------------------
# Context builder
# ---------------------------------------------------------------------------

def _build_context(df, anomaly_result, energy, water, hvac, efficiency) -> Dict:
    ctx: Dict = {}

    # Energy context
    if energy:
        ctx["avg_daily_kwh"]    = energy.avg_daily_kwh
        ctx["hvac_pct"]         = energy.hvac_pct
        ctx["weekday_avg"]      = energy.weekday_avg
        ctx["weekend_avg"]      = energy.weekend_avg
        ctx["total_kwh"]        = energy.total_kwh
        ctx["weekend_ratio"]    = energy.weekend_avg / max(energy.weekday_avg, 1)

    # Water context
    if water:
        ctx["avg_daily_kl"]     = water.avg_daily_kl
        ctx["total_kl"]         = water.total_kl
        ctx["potential_leak_days"]   = water.potential_leak_days
        ctx["water_per_occupant"]    = water.per_occupant_avg * 1000  # to L
        ctx["weekend_water_ratio"]   = water.weekend_avg / max(water.weekday_avg, 1)

    # HVAC context
    if hvac:
        ctx["after_hours_days"]  = hvac.after_hours_days
        ctx["hvac_share"]        = hvac.hvac_share_pct
        ctx["avg_hvac_hours"]    = hvac.avg_hvac_hours
        ctx["hvac_trend"]        = _hvac_trend(df)
        # HVAC-occupancy correlation
        if "occupancy" in df.columns and "hvac_kwh" in df.columns:
            try:
                ctx["hvac_occ_corr"] = float(
                    df[["occupancy", "hvac_kwh"]].dropna().corr().iloc[0, 1]
                )
            except Exception:
                ctx["hvac_occ_corr"] = 0.5

    # Anomaly context
    if anomaly_result and anomaly_result.trained:
        ctx["critical_anomalies"] = anomaly_result.critical_count
        ctx["high_anomalies"]     = anomaly_result.high_count
        ctx["total_anomalies"]    = anomaly_result.total_anomalies

    # Efficiency context
    if efficiency:
        ctx["overall_score"]   = efficiency.overall
        ctx["energy_score"]    = efficiency.energy_score
        ctx["water_score"]     = efficiency.water_score
        ctx["hvac_score"]      = efficiency.hvac_score

    # Data context
    if "is_weekend" in df.columns and "electricity_kwh" in df.columns:
        wd = df[df["is_weekend"] == 0]["electricity_kwh"].mean()
        we = df[df["is_weekend"] == 1]["electricity_kwh"].mean()
        ctx.setdefault("weekend_ratio", we / max(wd, 1))

    # After-hours proxy: consumption at night (if hour column is diverse)
    if "hour" in df.columns and df["hour"].nunique() > 2:
        night = df[df["hour"].isin([0, 1, 2, 3, 22, 23])]["electricity_kwh"]
        all_avg = df["electricity_kwh"].mean() if "electricity_kwh" in df.columns else 1
        night_avg = night.mean() if len(night) > 0 else 0
        ctx["after_hours_pct"] = night_avg / max(all_avg, 1) * 100
    else:
        # Proxy from HVAC after-hours
        ctx.setdefault("after_hours_pct", 25 if ctx.get("after_hours_days", 0) > 10 else 15)

    return ctx


def _hvac_trend(df: pd.DataFrame) -> str:
    """Detect whether HVAC consumption is trending up."""
    if "hvac_kwh" not in df.columns or len(df) < 60:
        return "stable"
    first_half = df.iloc[:len(df)//2]["hvac_kwh"].mean()
    second_half = df.iloc[len(df)//2:]["hvac_kwh"].mean()
    if second_half > first_half * 1.08:
        return "increasing"
    if second_half < first_half * 0.92:
        return "decreasing"
    return "stable"


# ---------------------------------------------------------------------------
# Trigger evaluator
# ---------------------------------------------------------------------------

def _evaluate_trigger(template: RecommendationTemplate, ctx: Dict):
    """Return (triggered: bool, evidence: str)."""
    cond = template.trigger_condition

    if cond == "general_improvement":
        return True, "This recommendation applies broadly to commercial buildings of this size."

    if cond == "after_hours_pct > 20%":
        v = ctx.get("after_hours_pct", 0)
        if v > 20:
            return True, f"After-hours consumption proxy is {v:.1f}% of average daily usage."
        return False, ""

    if cond == "critical_anomalies > 2":
        v = ctx.get("critical_anomalies", 0) + ctx.get("high_anomalies", 0)
        if v > 2:
            return True, f"{v} critical/high severity anomalies detected in the monitoring period."
        return False, ""

    if cond == "weekend_ratio > 0.6":
        v = ctx.get("weekend_ratio", 0)
        if v > 0.6:
            return True, f"Weekend consumption is {v*100:.1f}% of weekday consumption (threshold: 60%)."
        return False, ""

    if cond == "after_hours_days > 10":
        v = ctx.get("after_hours_days", 0)
        if v > 10:
            return True, f"HVAC operated after building hours on {v} days."
        return False, ""

    if cond == "indoor_temp_variance > 2":
        return True, "Indoor temperature monitoring available — setpoint review recommended."

    if cond == "hvac_trend_increasing":
        trend = ctx.get("hvac_trend", "stable")
        if trend == "increasing":
            return True, "HVAC energy consumption has increased in the second half of the monitoring period — potential degradation."
        return False, ""

    if cond == "hvac_occupancy_correlation < 0.5":
        v = ctx.get("hvac_occ_corr", 0.6)
        if v < 0.5:
            return True, f"HVAC-occupancy correlation is {v:.2f} — HVAC does not closely track occupancy."
        return False, ""

    if cond == "potential_leak_days > 3":
        v = ctx.get("potential_leak_days", 0)
        if v > 3:
            return True, f"{v} days of potential water leakage detected (high water usage during low occupancy)."
        return False, ""

    if cond == "water_per_occupant > 60":
        v = ctx.get("water_per_occupant", 0)
        if v > 60:
            return True, f"Per-occupant water usage is {v:.1f} L/person/day (threshold: 60 L)."
        return False, ""

    if cond == "weekend_water_ratio > 0.7":
        v = ctx.get("weekend_water_ratio", 0)
        if v > 0.7:
            return True, f"Weekend water usage is {v*100:.1f}% of weekday usage."
        return False, ""

    # Default: trigger if any anomalies exist
    return ctx.get("total_anomalies", 0) > 0, "Anomalies detected during monitoring period."


# ---------------------------------------------------------------------------
# Baseline and rank helpers
# ---------------------------------------------------------------------------

def _get_baseline(template: RecommendationTemplate, ctx: Dict, df: pd.DataFrame) -> float:
    """Return appropriate daily baseline consumption for savings calculation."""
    if template.applicable_unit == "kWh":
        return ctx.get("avg_daily_kwh", float(df["electricity_kwh"].mean()) if "electricity_kwh" in df.columns else 10000)
    if template.applicable_unit == "KL":
        return ctx.get("avg_daily_kl", float(df["water_kl"].mean()) if "water_kl" in df.columns else 200)
    return 1000.0


def _compute_rank(template: RecommendationTemplate, savings: SavingsEstimate, ctx: Dict) -> float:
    """Compute a numeric rank score for ordering recommendations."""
    priority_w = {"High": 3, "Medium": 2, "Low": 1}.get(template.priority, 1)
    horizon_w  = {
        "Immediate (0–7 days)":        4,
        "Short-term (1–3 months)":     3,
        "Medium-term (3–6 months)":    2,
        "Long-term (6+ months)":       1,
    }.get(template.horizon, 1)
    effort_w   = {"Easy": 3, "Medium": 2, "Hard": 1}.get(template.implementation_difficulty, 2)
    conf_w     = {"High": 1.2, "Medium": 1.0, "Low": 0.8}.get(template.confidence, 1.0)

    # Normalise savings to 0–1 scale (cap at ₹5 lakh/year)
    savings_norm = min(savings.annual_saving / 500_000, 1.0)

    return (priority_w * 0.35 + horizon_w * 0.20 + effort_w * 0.15 +
            savings_norm * 0.30) * conf_w
