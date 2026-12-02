"""
TowerIQ — Anomaly Detection
Uses Isolation Forest to detect abnormal consumption patterns.
"""

import logging
from dataclasses import dataclass, field
from typing import Any, Dict, List, Optional, Tuple

import numpy as np
import pandas as pd
from sklearn.ensemble import IsolationForest

from src.features.feature_engineering import build_anomaly_features
from src.utils.config import ANOMALY_CONTAMINATION, ANOMALY_SEVERITY_THRESHOLDS
from src.utils.helpers import compute_baseline, deviation_pct

logger = logging.getLogger(__name__)


# ---------------------------------------------------------------------------
# Result dataclass
# ---------------------------------------------------------------------------

@dataclass
class AnomalyResult:
    anomaly_df: pd.DataFrame          # Full input with anomaly columns added
    anomaly_records: pd.DataFrame     # Only the flagged rows
    total_anomalies: int
    critical_count: int
    high_count: int
    medium_count: int
    low_count: int
    trained: bool = True
    error_message: str = ""


# ---------------------------------------------------------------------------
# Main detection function
# ---------------------------------------------------------------------------

def detect_anomalies(df: pd.DataFrame) -> AnomalyResult:
    """
    Run Isolation Forest anomaly detection on *df*.

    Annotates the original DataFrame with:
    - anomaly_flag  (1 = anomaly)
    - anomaly_score (raw IF decision score)
    - anomaly_severity
    - anomaly_system
    - anomaly_deviation_pct
    - anomaly_expected
    - anomaly_explanation
    """
    if len(df) < 20:
        return AnomalyResult(
            anomaly_df=df.copy(), anomaly_records=pd.DataFrame(),
            total_anomalies=0, critical_count=0, high_count=0, medium_count=0, low_count=0,
            trained=False, error_message="Insufficient data for anomaly detection (min 20 rows).",
        )

    try:
        X, feat_names = build_anomaly_features(df)
        if len(X) < 20 or len(feat_names) == 0:
            return AnomalyResult(
                anomaly_df=df.copy(), anomaly_records=pd.DataFrame(),
                total_anomalies=0, critical_count=0, high_count=0, medium_count=0, low_count=0,
                trained=False, error_message="Not enough features for anomaly detection.",
            )

        contamination = min(ANOMALY_CONTAMINATION, 0.5)
        iso = IsolationForest(
            contamination=contamination,
            n_estimators=100,
            random_state=42,
            n_jobs=-1,
        )
        preds   = iso.fit_predict(X)       # -1 = anomaly, 1 = normal
        scores  = iso.decision_function(X) # lower = more anomalous

        result_df = df.copy()
        # Align index
        result_df = result_df.iloc[X.index]
        result_df = result_df.reset_index(drop=True)

        result_df["anomaly_flag"]  = (preds == -1).astype(int)
        result_df["anomaly_score"] = -scores  # Flip: higher → more anomalous

        # Compute baselines for deviation
        result_df = _annotate_anomalies(result_df)

        anomaly_records = result_df[result_df["anomaly_flag"] == 1].copy()
        severity_counts = anomaly_records["anomaly_severity"].value_counts()

        return AnomalyResult(
            anomaly_df=result_df,
            anomaly_records=anomaly_records,
            total_anomalies=len(anomaly_records),
            critical_count=int(severity_counts.get("Critical", 0)),
            high_count=int(severity_counts.get("High", 0)),
            medium_count=int(severity_counts.get("Medium", 0)),
            low_count=int(severity_counts.get("Low", 0)),
            trained=True,
        )

    except Exception as exc:
        logger.exception("Anomaly detection failed: %s", exc)
        return AnomalyResult(
            anomaly_df=df.copy(), anomaly_records=pd.DataFrame(),
            total_anomalies=0, critical_count=0, high_count=0, medium_count=0, low_count=0,
            trained=False, error_message=str(exc),
        )


# ---------------------------------------------------------------------------
# Annotation helpers
# ---------------------------------------------------------------------------

def _annotate_anomalies(df: pd.DataFrame) -> pd.DataFrame:
    """Add severity, system, deviation, and explanation columns."""

    # Choose the primary column for deviation calculation
    primary_map = [
        ("electricity_kwh", "Electricity"),
        ("water_kl",        "Water"),
        ("hvac_kwh",        "HVAC"),
        ("peak_demand_kva", "Peak Demand"),
    ]

    sevs, systems, devs, expecteds, explanations = [], [], [], [], []

    for _, row in df.iterrows():
        flag = row.get("anomaly_flag", 0)
        score = row.get("anomaly_score", 0)

        if flag == 0:
            sevs.append("Normal")
            systems.append("—")
            devs.append(0.0)
            expecteds.append(np.nan)
            explanations.append("")
            continue

        # Identify the most deviant system
        worst_dev, worst_sys, worst_actual, worst_expected = 0, "General", np.nan, np.nan
        for col, sys_name in primary_map:
            if col not in df.columns:
                continue
            baseline = float(df[col].median())
            actual   = row.get(col, np.nan)
            if pd.isna(actual) or baseline == 0:
                continue
            dev = abs(deviation_pct(float(actual), baseline))
            if dev > worst_dev:
                worst_dev, worst_sys, worst_actual, worst_expected = dev, sys_name, actual, baseline

        sev = _classify_severity(worst_dev)
        explanation = _generate_explanation(worst_sys, worst_dev, worst_actual, worst_expected, row)

        sevs.append(sev)
        systems.append(worst_sys)
        devs.append(round(worst_dev, 1))
        expecteds.append(round(worst_expected, 1) if not pd.isna(worst_expected) else np.nan)
        explanations.append(explanation)

    df["anomaly_severity"]     = sevs
    df["anomaly_system"]       = systems
    df["anomaly_deviation_pct"]= devs
    df["anomaly_expected"]     = expecteds
    df["anomaly_explanation"]  = explanations

    return df


def _classify_severity(deviation: float) -> str:
    """Map deviation percentage to severity label."""
    t = ANOMALY_SEVERITY_THRESHOLDS
    if deviation >= t["critical"]:
        return "Critical"
    if deviation >= t["high"]:
        return "High"
    if deviation >= t["medium"]:
        return "Medium"
    return "Low"


def _generate_explanation(system: str, dev_pct: float,
                           actual: float, expected: float,
                           row: pd.Series) -> str:
    """Generate a human-readable explanation for a detected anomaly."""
    direction = "above" if actual > expected else "below"
    base = (
        f"{system} consumption is {dev_pct:.1f}% {direction} the historical median "
        f"(observed: {actual:.1f}, expected: {expected:.1f})."
    )

    hints = []
    weekend = row.get("is_weekend", 0)
    hour    = row.get("hour", 12)
    occ     = row.get("occupancy", None)

    if weekend and actual > expected * 1.3:
        hints.append("Unusually high weekend usage.")
    if isinstance(occ, (int, float)) and occ < 50 and actual > expected:
        hints.append("High consumption during low occupancy.")
    if system == "HVAC" and actual > expected * 1.5:
        hints.append("HVAC overrun — check schedule or refrigerant.")
    if system == "Water" and actual > expected * 2:
        hints.append("Possible leak or unscheduled irrigation.")

    return " ".join([base] + hints) + " Requires investigation."
