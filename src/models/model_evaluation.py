"""
TowerIQ — Model Evaluation Utilities
Shared helpers for computing and formatting model performance metrics.
"""

import numpy as np
import pandas as pd
from sklearn.metrics import mean_absolute_error, mean_squared_error, r2_score
from typing import Dict, Optional


def compute_metrics(y_true: pd.Series, y_pred: pd.Series) -> Dict[str, float]:
    """Return MAE, RMSE, and R² for a prediction series."""
    y_true = np.array(y_true)
    y_pred = np.array(y_pred)
    mask = ~(np.isnan(y_true) | np.isnan(y_pred))
    y_true, y_pred = y_true[mask], y_pred[mask]
    if len(y_true) == 0:
        return {"MAE": None, "RMSE": None, "R2": None}
    return {
        "MAE":  round(float(mean_absolute_error(y_true, y_pred)), 2),
        "RMSE": round(float(np.sqrt(mean_squared_error(y_true, y_pred))), 2),
        "R2":   round(float(r2_score(y_true, y_pred)), 4),
    }


def metrics_summary_df(metrics_dict: Dict[str, Dict]) -> pd.DataFrame:
    """Convert nested metrics dict to a tidy DataFrame."""
    rows = []
    for model_name, m in metrics_dict.items():
        rows.append({
            "Model": model_name,
            "MAE":   m.get("MAE"),
            "RMSE":  m.get("RMSE"),
            "R²":    m.get("R2"),
        })
    return pd.DataFrame(rows)


def mape(y_true: pd.Series, y_pred: pd.Series) -> Optional[float]:
    """Return Mean Absolute Percentage Error, or None if any true value is 0."""
    y_true = np.array(y_true, dtype=float)
    y_pred = np.array(y_pred, dtype=float)
    if np.any(y_true == 0):
        return None
    return round(float(np.mean(np.abs((y_true - y_pred) / y_true)) * 100), 2)
