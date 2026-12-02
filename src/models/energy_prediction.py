"""
TowerIQ — Electricity Consumption Prediction
Trains, evaluates, and predicts electricity usage using multiple models.
"""

import logging
import os
import pickle
from dataclasses import dataclass, field
from typing import Any, Dict, List, Optional, Tuple

import numpy as np
import pandas as pd
from sklearn.ensemble import GradientBoostingRegressor, RandomForestRegressor
from sklearn.linear_model import LinearRegression
from sklearn.metrics import mean_absolute_error, mean_squared_error, r2_score

from src.data.preprocessing import time_split
from src.features.feature_engineering import build_energy_features, build_forecast_features
from src.utils.config import MIN_TRAINING_ROWS, MODELS_DIR
from src.utils.helpers import ensure_dir

logger = logging.getLogger(__name__)


# ---------------------------------------------------------------------------
# Result dataclass
# ---------------------------------------------------------------------------

@dataclass
class EnergyModelResult:
    best_model_name: str
    best_model: Any
    feature_names: List[str]
    metrics: Dict[str, Dict[str, float]]   # model_name → {mae, rmse, r2}
    train_period: Tuple[pd.Timestamp, pd.Timestamp]
    test_period: Tuple[pd.Timestamp, pd.Timestamp]
    y_test: pd.Series
    y_pred: pd.Series
    test_timestamps: pd.Series
    feature_importance: Optional[pd.DataFrame]
    forecast_7d: Optional[pd.DataFrame]
    forecast_30d: Optional[pd.DataFrame]
    trained: bool = True
    error_message: str = ""


# ---------------------------------------------------------------------------
# Main training function
# ---------------------------------------------------------------------------

def train_energy_model(
    df: pd.DataFrame,
    save_model: bool = True,
) -> EnergyModelResult:
    """
    Train electricity prediction models and return an EnergyModelResult.

    Uses time-aware train/test split.  Compares LinearRegression,
    RandomForestRegressor, and GradientBoostingRegressor.
    """
    if len(df) < MIN_TRAINING_ROWS:
        return EnergyModelResult(
            best_model_name="", best_model=None, feature_names=[],
            metrics={}, train_period=(None, None), test_period=(None, None),
            y_test=pd.Series(), y_pred=pd.Series(), test_timestamps=pd.Series(),
            feature_importance=None, forecast_7d=None, forecast_30d=None,
            trained=False, error_message=f"Insufficient data: {len(df)} rows < {MIN_TRAINING_ROWS}",
        )

    try:
        X, y, feat_names = build_energy_features(df)
        if len(X) < MIN_TRAINING_ROWS:
            return _not_trained(f"After feature extraction: only {len(X)} usable rows.")

        # Time-aware split
        split_idx = int(len(X) * 0.8)
        X_train, X_test = X.iloc[:split_idx], X.iloc[split_idx:]
        y_train, y_test = y.iloc[:split_idx], y.iloc[split_idx:]

        # Timestamps for the test window
        ts_col = df["timestamp"].iloc[y.index] if "timestamp" in df.columns else pd.Series(range(len(y)))
        test_ts = ts_col.iloc[split_idx:].reset_index(drop=True)
        train_ts = ts_col.iloc[:split_idx]

        models = {
            "Linear Regression":    LinearRegression(),
            "Random Forest":        RandomForestRegressor(n_estimators=100, random_state=42, n_jobs=-1),
            "Gradient Boosting":    GradientBoostingRegressor(n_estimators=100, random_state=42),
        }

        metrics: Dict[str, Dict[str, float]] = {}
        best_name, best_r2, best_model_obj, best_preds = "", -np.inf, None, None

        for name, model in models.items():
            try:
                model.fit(X_train, y_train)
                preds = model.predict(X_test)
                mae  = mean_absolute_error(y_test, preds)
                rmse = np.sqrt(mean_squared_error(y_test, preds))
                r2   = r2_score(y_test, preds)
                metrics[name] = {"MAE": round(mae, 2), "RMSE": round(rmse, 2), "R2": round(r2, 4)}
                logger.info("  %s → MAE=%.1f  RMSE=%.1f  R²=%.4f", name, mae, rmse, r2)
                if r2 > best_r2:
                    best_r2, best_name, best_model_obj = r2, name, model
                    best_preds = pd.Series(preds, index=y_test.index)
            except Exception as exc:
                logger.warning("Model %s failed: %s", name, exc)
                metrics[name] = {"MAE": None, "RMSE": None, "R2": None}

        if best_model_obj is None:
            return _not_trained("All models failed to train.")

        # Feature importance
        fi_df = _feature_importance(best_model_obj, feat_names, best_name)

        # Forecasting
        forecast_7d  = _make_forecast(best_model_obj, df, feat_names, 7)
        forecast_30d = _make_forecast(best_model_obj, df, feat_names, 30)

        if save_model:
            _save_model(best_model_obj, "energy_model.pkl")

        return EnergyModelResult(
            best_model_name=best_name,
            best_model=best_model_obj,
            feature_names=feat_names,
            metrics=metrics,
            train_period=(train_ts.min(), train_ts.max()),
            test_period=(test_ts.min(), test_ts.max()),
            y_test=y_test.reset_index(drop=True),
            y_pred=best_preds.reset_index(drop=True),
            test_timestamps=test_ts,
            feature_importance=fi_df,
            forecast_7d=forecast_7d,
            forecast_30d=forecast_30d,
            trained=True,
        )

    except Exception as exc:
        logger.exception("Energy model training error: %s", exc)
        return _not_trained(str(exc))


# ---------------------------------------------------------------------------
# Private helpers
# ---------------------------------------------------------------------------

def _not_trained(msg: str) -> EnergyModelResult:
    return EnergyModelResult(
        best_model_name="", best_model=None, feature_names=[],
        metrics={}, train_period=(None, None), test_period=(None, None),
        y_test=pd.Series(), y_pred=pd.Series(), test_timestamps=pd.Series(),
        feature_importance=None, forecast_7d=None, forecast_30d=None,
        trained=False, error_message=msg,
    )


def _feature_importance(model: Any, feature_names: List[str], model_name: str) -> Optional[pd.DataFrame]:
    """Return a sorted feature importance DataFrame when available."""
    try:
        if hasattr(model, "feature_importances_"):
            fi = pd.DataFrame({
                "feature":    feature_names,
                "importance": model.feature_importances_,
            }).sort_values("importance", ascending=False)
            return fi
        if hasattr(model, "coef_"):
            fi = pd.DataFrame({
                "feature":    feature_names,
                "importance": np.abs(model.coef_),
            }).sort_values("importance", ascending=False)
            return fi
    except Exception:
        pass
    return None


def _make_forecast(model: Any, df: pd.DataFrame, feat_names: List[str],
                   horizon: int) -> Optional[pd.DataFrame]:
    """Generate *horizon*-day forecast."""
    try:
        future = build_forecast_features(df, horizon_days=horizon)
        if future is None or len(future) == 0:
            return None
        available = [f for f in feat_names if f in future.columns]
        if not available:
            return None
        missing = [f for f in feat_names if f not in available]
        for m in missing:
            future[m] = 0
        X_future = future[feat_names]
        preds = model.predict(X_future)
        return pd.DataFrame({
            "timestamp":        future["timestamp"],
            "forecast_kwh":     np.maximum(preds, 0).round(1),
        })
    except Exception as exc:
        logger.warning("Forecast failed: %s", exc)
        return None


def _save_model(model: Any, filename: str) -> None:
    ensure_dir(MODELS_DIR)
    path = os.path.join(MODELS_DIR, filename)
    with open(path, "wb") as fh:
        pickle.dump(model, fh)
    logger.info("Model saved → %s", path)
