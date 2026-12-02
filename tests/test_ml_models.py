"""
TowerIQ — Tests: ML Models
Tests energy prediction, water prediction, anomaly detection.
"""

import os
import sys
import pytest
import numpy as np
import pandas as pd

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))


def _get_processed_df(n=200):
    from src.data.synthetic_data import generate_synthetic_dataset
    from src.data.preprocessing import preprocess
    raw = generate_synthetic_dataset(days=n, save=False)
    return preprocess(raw)


class TestEnergyModel:
    def test_trains_successfully(self):
        from src.models.energy_prediction import train_energy_model
        df = _get_processed_df(200)
        result = train_energy_model(df, save_model=False)
        assert result.trained, f"Model failed: {result.error_message}"

    def test_produces_predictions(self):
        from src.models.energy_prediction import train_energy_model
        df = _get_processed_df(200)
        result = train_energy_model(df, save_model=False)
        assert result.trained
        assert len(result.y_pred) > 0
        assert len(result.y_test) == len(result.y_pred)

    def test_metrics_in_valid_range(self):
        from src.models.energy_prediction import train_energy_model
        df = _get_processed_df(200)
        result = train_energy_model(df, save_model=False)
        assert result.trained
        m = result.metrics.get(result.best_model_name, {})
        assert m.get("MAE") is not None and m["MAE"] >= 0
        assert m.get("R2") is not None and m["R2"] <= 1.0

    def test_forecast_7d_shape(self):
        from src.models.energy_prediction import train_energy_model
        df = _get_processed_df(200)
        result = train_energy_model(df, save_model=False)
        if result.trained and result.forecast_7d is not None:
            assert len(result.forecast_7d) == 7
            assert "timestamp" in result.forecast_7d.columns
            assert "forecast_kwh" in result.forecast_7d.columns

    def test_insufficient_data_returns_not_trained(self):
        from src.models.energy_prediction import train_energy_model
        df = _get_processed_df(10)
        result = train_energy_model(df, save_model=False)
        assert not result.trained

    def test_no_negative_predictions(self):
        from src.models.energy_prediction import train_energy_model
        df = _get_processed_df(200)
        result = train_energy_model(df, save_model=False)
        if result.trained:
            assert (result.y_pred >= 0).all()


class TestWaterModel:
    def test_trains_successfully(self):
        from src.models.water_prediction import train_water_model
        df = _get_processed_df(200)
        result = train_water_model(df, save_model=False)
        assert result.trained, f"Water model failed: {result.error_message}"

    def test_missing_water_column(self):
        from src.models.water_prediction import train_water_model
        df = _get_processed_df(200)
        df = df.drop(columns=["water_kl"])
        result = train_water_model(df, save_model=False)
        assert not result.trained

    def test_metrics_computed(self):
        from src.models.water_prediction import train_water_model
        df = _get_processed_df(200)
        result = train_water_model(df, save_model=False)
        if result.trained:
            assert len(result.metrics) > 0
            m = result.metrics.get(result.best_model_name, {})
            assert m.get("MAE") is not None


class TestAnomalyDetection:
    def test_detects_anomalies(self):
        from src.models.anomaly_detection import detect_anomalies
        df = _get_processed_df(200)
        result = detect_anomalies(df)
        assert result.trained
        assert result.total_anomalies > 0
        assert result.total_anomalies < len(df) * 0.2  # Less than 20% flagged

    def test_severity_classification(self):
        from src.models.anomaly_detection import detect_anomalies
        df = _get_processed_df(200)
        result = detect_anomalies(df)
        if result.trained and len(result.anomaly_records) > 0:
            assert "anomaly_severity" in result.anomaly_records.columns
            valid_sev = {"Critical","High","Medium","Low"}
            assert set(result.anomaly_records["anomaly_severity"].unique()).issubset(valid_sev)

    def test_anomaly_df_has_flag_column(self):
        from src.models.anomaly_detection import detect_anomalies
        df = _get_processed_df(200)
        result = detect_anomalies(df)
        if result.trained:
            assert "anomaly_flag" in result.anomaly_df.columns

    def test_insufficient_data(self):
        from src.models.anomaly_detection import detect_anomalies
        df = _get_processed_df(10)
        result = detect_anomalies(df)
        assert not result.trained

    def test_counts_sum_correctly(self):
        from src.models.anomaly_detection import detect_anomalies
        df = _get_processed_df(200)
        result = detect_anomalies(df)
        if result.trained:
            total = result.critical_count + result.high_count + result.medium_count + result.low_count
            assert total == result.total_anomalies


class TestModelEvaluation:
    def test_compute_metrics(self):
        from src.models.model_evaluation import compute_metrics
        y_true = pd.Series([100, 200, 300, 400, 500])
        y_pred = pd.Series([110, 190, 310, 390, 510])
        m = compute_metrics(y_true, y_pred)
        assert "MAE" in m and m["MAE"] > 0
        assert "RMSE" in m and m["RMSE"] > 0
        assert "R2" in m

    def test_metrics_with_perfect_predictions(self):
        from src.models.model_evaluation import compute_metrics
        y = pd.Series([100, 200, 300])
        m = compute_metrics(y, y)
        assert m["MAE"] == 0
        assert m["RMSE"] == 0
        assert abs(m["R2"] - 1.0) < 1e-6

    def test_metrics_with_empty_series(self):
        from src.models.model_evaluation import compute_metrics
        m = compute_metrics(pd.Series([], dtype=float), pd.Series([], dtype=float))
        assert m["MAE"] is None
