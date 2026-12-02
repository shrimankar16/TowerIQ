"""
TowerIQ — Building Efficiency Scoring
Computes a 0–100 Building Efficiency Index with sub-scores per category.

Methodology is fully explained and configurable.  Scores are based on
percentile benchmarks derived from the available dataset — they are NOT
official industry certifications.
"""

import logging
from dataclasses import dataclass
from typing import Dict, List, Optional

import numpy as np
import pandas as pd

from src.utils.config import EFFICIENCY_WEIGHTS, SCORE_BANDS
from src.utils.helpers import score_label, score_color, normalize_series

logger = logging.getLogger(__name__)


# ---------------------------------------------------------------------------
# Result dataclass
# ---------------------------------------------------------------------------

@dataclass
class EfficiencyScore:
    overall: float
    energy_score: float
    water_score: float
    hvac_score: float
    operational_score: float
    label: str
    color: str
    weights: Dict[str, float]
    explanations: Dict[str, str]
    provisional: bool
    provisional_reason: str


# ---------------------------------------------------------------------------
# Main scoring function
# ---------------------------------------------------------------------------

def compute_efficiency_score(
    df: pd.DataFrame,
    weights: Optional[Dict[str, float]] = None,
    electricity_tariff: float = 8.5,
) -> EfficiencyScore:
    """
    Compute building efficiency scores.

    Parameters
    ----------
    df:                   Preprocessed building DataFrame.
    weights:              Override default category weights.
    electricity_tariff:   Used in operational calculations.

    Returns
    -------
    EfficiencyScore with overall and per-category scores (0–100).
    """
    if weights is None:
        weights = dict(EFFICIENCY_WEIGHTS)

    # Normalise weights to sum to 1.0
    total_w = sum(weights.values())
    weights = {k: v / total_w for k, v in weights.items()}

    explanations: Dict[str, str] = {}
    provisional = False
    provisional_reason = ""

    # ------------------------------------------------------------------
    # Energy score
    # ------------------------------------------------------------------
    energy_score, e_expl = _energy_score(df)
    explanations["energy"] = e_expl

    # ------------------------------------------------------------------
    # Water score
    # ------------------------------------------------------------------
    water_score, w_expl = _water_score(df)
    explanations["water"] = w_expl
    if water_score is None:
        water_score = 50.0
        provisional = True
        provisional_reason += "Water data unavailable — water score estimated at 50. "

    # ------------------------------------------------------------------
    # HVAC score
    # ------------------------------------------------------------------
    hvac_score, h_expl = _hvac_score(df)
    explanations["hvac"] = h_expl
    if hvac_score is None:
        hvac_score = 50.0
        provisional = True
        provisional_reason += "HVAC data unavailable — HVAC score estimated at 50. "

    # ------------------------------------------------------------------
    # Operational score
    # ------------------------------------------------------------------
    op_score, o_expl = _operational_score(df)
    explanations["operational"] = o_expl

    # ------------------------------------------------------------------
    # Weighted overall
    # ------------------------------------------------------------------
    overall = (
        weights.get("energy",      0.35) * energy_score +
        weights.get("water",       0.20) * water_score  +
        weights.get("hvac",        0.25) * hvac_score   +
        weights.get("operational", 0.20) * op_score
    )
    overall = round(np.clip(overall, 0, 100), 1)

    return EfficiencyScore(
        overall=overall,
        energy_score=round(energy_score, 1),
        water_score=round(water_score, 1),
        hvac_score=round(hvac_score, 1),
        operational_score=round(op_score, 1),
        label=score_label(overall),
        color=score_color(overall),
        weights=weights,
        explanations=explanations,
        provisional=provisional,
        provisional_reason=provisional_reason.strip(),
    )


# ---------------------------------------------------------------------------
# Sub-score functions
# ---------------------------------------------------------------------------

def _energy_score(df: pd.DataFrame):
    """Score energy efficiency (0–100). Higher is better."""
    if "electricity_kwh" not in df.columns or len(df) == 0:
        return 50.0, "No electricity data."

    # Energy intensity: kWh/day/occupant vs a typical benchmark
    # Typical good commercial: ~5–8 kWh/day/person
    if "occupancy" in df.columns:
        avg_occ = float(df["occupancy"].replace(0, np.nan).mean())
    else:
        avg_occ = 2000.0

    avg_daily = float(df["electricity_kwh"].mean())
    intensity = avg_daily / max(avg_occ, 1)

    # Score: 100 at ≤5 kWh/person/day, 0 at ≥25 kWh/person/day
    score = 100 - (intensity - 5) / (25 - 5) * 100
    score = float(np.clip(score, 0, 100))

    # Penalty for high peak demand ratio
    if "peak_demand_kva" in df.columns:
        load_factor = avg_daily / max(float(df["peak_demand_kva"].mean()) * 24, 1)
        if load_factor < 0.5:
            score -= 5  # Poor load factor

    # Reward for recent improving trend
    if len(df) >= 60:
        first_half = df.iloc[:len(df)//2]["electricity_kwh"].mean()
        second_half = df.iloc[len(df)//2:]["electricity_kwh"].mean()
        if second_half < first_half:
            score = min(100, score + 3)

    score = float(np.clip(score, 0, 100))
    expl = (
        f"Average daily consumption: {avg_daily:.0f} kWh. "
        f"Per-occupant intensity: {intensity:.2f} kWh/person/day. "
        f"Score benchmarks: 100 at ≤5 kWh/person/day, 0 at ≥25 kWh/person/day."
    )
    return score, expl


def _water_score(df: pd.DataFrame):
    """Score water efficiency (0–100)."""
    if "water_kl" not in df.columns:
        return None, "No water data available."

    if "occupancy" in df.columns:
        avg_occ = float(df["occupancy"].replace(0, np.nan).mean())
    else:
        avg_occ = 2000.0

    avg_daily_kl = float(df["water_kl"].mean())
    # kL/person/day: 0.04 excellent, 0.12 poor (commercial benchmark)
    per_person = avg_daily_kl / max(avg_occ, 1)
    score = 100 - (per_person - 0.04) / (0.12 - 0.04) * 100
    score = float(np.clip(score, 0, 100))

    expl = (
        f"Average daily water: {avg_daily_kl:.1f} KL. "
        f"Per-occupant: {per_person*1000:.1f} L/person/day. "
        f"Score range: 100 at ≤40 L/person/day, 0 at ≥120 L/person/day."
    )
    return score, expl


def _hvac_score(df: pd.DataFrame):
    """Score HVAC efficiency (0–100)."""
    if "hvac_kwh" not in df.columns:
        return None, "No HVAC data available."

    # HVAC share of total electricity (benchmark: ideal ≤35%, poor >60%)
    if "electricity_kwh" in df.columns and df["electricity_kwh"].sum() > 0:
        hvac_share = df["hvac_kwh"].sum() / df["electricity_kwh"].sum() * 100
    else:
        hvac_share = 45.0

    score = 100 - (hvac_share - 35) / (60 - 35) * 100
    score = float(np.clip(score, 0, 100))

    # After-hours penalty
    if "hvac_hours" in df.columns and "operating_hours" in df.columns:
        after_hours = (df["hvac_hours"] > df["operating_hours"] + 1).mean()
        score -= float(after_hours * 20)

    # Temperature correlation bonus (high corr = appropriate response to weather)
    if "outdoor_temp_c" in df.columns:
        try:
            corr = abs(df[["hvac_kwh", "outdoor_temp_c"]].corr().iloc[0, 1])
            if corr > 0.7:
                score = min(100, score + 5)
        except Exception:
            pass

    score = float(np.clip(score, 0, 100))
    expl = (
        f"HVAC share of electricity: {hvac_share:.1f}%. "
        f"Benchmark: ≤35% → 100, ≥60% → 0. "
        f"After-hours usage penalised."
    )
    return score, expl


def _operational_score(df: pd.DataFrame):
    """Score operational efficiency (0–100)."""
    score = 70.0  # start at a reasonable baseline

    # Reward consistent occupancy-driven consumption
    if "occupancy" in df.columns and "electricity_kwh" in df.columns:
        try:
            corr = abs(df[["occupancy", "electricity_kwh"]].dropna().corr().iloc[0, 1])
            if corr > 0.6:
                score += 10
        except Exception:
            pass

    # Penalise excessive weekend consumption
    if "is_weekend" in df.columns:
        wd_avg = df[df["is_weekend"] == 0]["electricity_kwh"].mean() if "electricity_kwh" in df.columns else 1
        we_avg = df[df["is_weekend"] == 1]["electricity_kwh"].mean() if "electricity_kwh" in df.columns else 1
        ratio = we_avg / wd_avg if wd_avg > 0 else 1
        if ratio > 0.6:  # weekend should be <60% of weekday
            score -= (ratio - 0.6) * 50

    # Data completeness reward
    completeness = 1 - df.isna().mean().mean()
    score += completeness * 10

    score = float(np.clip(score, 0, 100))
    expl = (
        "Operational score reflects occupancy-consumption alignment, "
        "weekend usage patterns, and data completeness. "
        "Higher = better operational discipline."
    )
    return score, expl
