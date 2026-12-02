"""
TowerIQ — Water Consumption Prediction
Trains regression models to predict daily water usage.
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

from src.features.feature_engineering import build_water_features, build_forecast_features
from src.utils.config import MIN_TRAINING_ROWS, MODELS_DIR
from src.utils.helpers import ensure_dir

logger = logging.getLogger(__name__)


@dataclass
class WaterModelResult:
    best_model_name: str
    best_model: Any
    feature_names: List[str]
    metrics: Dict[str, Dict[str, float]]
    train_period: Tuple
    test_period: Tuple
    y_test: pd.Series
    y_pred: pd.Series
    test_timestamps: pd.Series
    feature_importance: Optional[pd.DataFrame]
    forecast_7d: Optional[pd.DataFrame]
    trained: bool = True
    error_message: str = ""


def train_water_model(
    df: pd.DataFrame,
    save_model: bool = True,
) -> WaterModelResult:
    """Train water consumption prediction models."""

    if "water_kl" not in df.columns or len(df) < MIN_TRAINING_ROWS:
        return _not_trained("water_kl column missing or insufficient data.")

    try:
        X, y, feat_names = build_water_features(df)
        if len(X) < MIN_TRAINING_ROWS:
            return _not_trained(f"Only {len(X)} usable rows after feature extraction.")

        split_idx = int(len(X) * 0.8)
        X_train, X_test = X.iloc[:split_idx], X.iloc[split_idx:]
        y_train, y_test = y.iloc[:split_idx], y.iloc[split_idx:]

        ts_col = df["timestamp"].iloc[y.index] if "timestamp" in df.columns else pd.Series(range(len(y)))
        test_ts = ts_col.iloc[split_idx:].reset_index(drop=True)
        train_ts = ts_col.iloc[:split_idx]

        models = {
            "Linear Regression": LinearRegression(),
            "Random Forest":     RandomForestRegressor(n_estimators=100, random_state=42, n_jobs=-1),
            "Gradient Boosting": GradientBoostingRegressor(n_estimators=100, random_state=42),
        }

        metrics: Dict[str, Dict[str, float]] = {}
        best_name, best_r2, best_obj, best_preds = "", -np.inf, None, None

        for name, model in models.items():
            try:
                model.fit(X_train, y_train)
                preds = model.predict(X_test)
                mae  = mean_absolute_error(y_test, preds)
                rmse = np.sqrt(mean_squared_error(y_test, preds))
                r2   = r2_score(y_test, preds)
                metrics[name] = {"MAE": round(mae, 2), "RMSE": round(rmse, 2), "R2": round(r2, 4)}
                logger.info("  Water %s → MAE=%.2f  RMSE=%.2f  R²=%.4f", name, mae, rmse, r2)
                if r2 > best_r2:
                    best_r2, best_name, best_obj = r2, name, model
                    best_preds = pd.Series(preds, index=y_test.index)
            except Exception as exc:
                logger.warning("Water model %s failed: %s", name, exc)
                metrics[name] = {"MAE": None, "RMSE": None, "R2": None}

        if best_obj is None:
            return _not_trained("All water models failed.")

        fi_df = _feature_importance(best_obj, feat_names)

        forecast_7d = _make_forecast(best_obj, df, feat_names, 7)

        if save_model:
            ensure_dir(MODELS_DIR)
            path = os.path.join(MODELS_DIR, "water_model.pkl")
            with open(path, "wb") as fh:
                pickle.dump(best_obj, fh)

        return WaterModelResult(
            best_model_name=best_name, best_model=best_obj,
            feature_names=feat_names, metrics=metrics,
            train_period=(train_ts.min(), train_ts.max()),
            test_period=(test_ts.min(), test_ts.max()),
            y_test=y_test.reset_index(drop=True),
            y_pred=best_preds.reset_index(drop=True),
            test_timestamps=test_ts,
            feature_importance=fi_df,
            forecast_7d=forecast_7d,
            trained=True,
        )

    except Exception as exc:
        logger.exception("Water model error: %s", exc)
        return _not_trained(str(exc))


def _not_trained(msg: str) -> WaterModelResult:
    return WaterModelResult(
        best_model_name="", best_model=None, feature_names=[],
        metrics={}, train_period=(None, None), test_period=(None, None),
        y_test=pd.Series(), y_pred=pd.Series(), test_timestamps=pd.Series(),
        feature_importance=None, forecast_7d=None,
        trained=False, error_message=msg,
    )


def _feature_importance(model: Any, feat_names: List[str]) -> Optional[pd.DataFrame]:
    try:
        if hasattr(model, "feature_importances_"):
            return pd.DataFrame({
                "feature": feat_names,
                "importance": model.feature_importances_,
            }).sort_values("importance", ascending=False)
        if hasattr(model, "coef_"):
            return pd.DataFrame({
                "feature": feat_names,
                "importance": np.abs(model.coef_),
            }).sort_values("importance", ascending=False)
    except Exception:
        pass
    return None


def _make_forecast(model: Any, df: pd.DataFrame,
                   feat_names: List[str], horizon: int) -> Optional[pd.DataFrame]:
    try:
        future = build_forecast_features(df, horizon_days=horizon)
        if future is None or len(future) == 0:
            return None
        for f in feat_names:
            if f not in future.columns:
                future[f] = 0
        preds = model.predict(future[feat_names])
        return pd.DataFrame({
            "timestamp":    future["timestamp"],
            "forecast_kl":  np.maximum(preds, 0).round(2),
        })
    except Exception as exc:
        logger.warning("Water forecast failed: %s", exc)
        return None
