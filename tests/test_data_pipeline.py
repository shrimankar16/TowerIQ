"""
TowerIQ — Tests: Data Pipeline
Tests data loading, validation, preprocessing, and feature engineering.
"""

import os
import sys
import io
import pytest
import pandas as pd
import numpy as np

# Ensure src is importable from tests
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))


class TestSyntheticData:
    def test_generates_365_rows(self):
        from src.data.synthetic_data import generate_synthetic_dataset
        df = generate_synthetic_dataset(days=365, save=False)
        assert len(df) == 365

    def test_required_columns_present(self):
        from src.data.synthetic_data import generate_synthetic_dataset
        df = generate_synthetic_dataset(days=90, save=False)
        for col in ["timestamp", "electricity_kwh", "water_kl", "hvac_kwh"]:
            assert col in df.columns, f"Missing column: {col}"

    def test_no_negative_consumption(self):
        from src.data.synthetic_data import generate_synthetic_dataset
        df = generate_synthetic_dataset(days=90, save=False)
        for col in ["electricity_kwh", "water_kl", "hvac_kwh"]:
            assert (df[col] >= 0).all(), f"Negative values in {col}"

    def test_timestamps_are_unique(self):
        from src.data.synthetic_data import generate_synthetic_dataset
        df = generate_synthetic_dataset(days=90, save=False)
        assert df["timestamp"].nunique() == len(df)

    def test_sample_template_has_7_rows(self):
        from src.data.synthetic_data import generate_sample_template
        tpl = generate_sample_template()
        assert len(tpl) == 7
        assert "timestamp" in tpl.columns
        assert "electricity_kwh" in tpl.columns


class TestValidation:
    def test_valid_dataframe(self):
        from src.data.validation import validate_dataframe
        df = pd.DataFrame({
            "timestamp": pd.date_range("2024-01-01", periods=100, freq="D"),
            "electricity_kwh": np.random.uniform(10000, 15000, 100),
            "water_kl": np.random.uniform(150, 250, 100),
        })
        report = validate_dataframe(df)
        assert report.is_valid
        assert report.row_count == 100

    def test_empty_dataframe_fails(self):
        from src.data.validation import validate_dataframe
        report = validate_dataframe(pd.DataFrame())
        assert not report.is_valid

    def test_missing_required_column(self):
        from src.data.validation import validate_dataframe
        df = pd.DataFrame({"water_kl": [100, 200, 300]})
        report = validate_dataframe(df)
        assert not report.is_valid
        assert "electricity_kwh" in report.missing_required

    def test_duplicate_timestamps_detected(self):
        from src.data.validation import validate_dataframe
        dates = ["2024-01-01"] * 5 + pd.date_range("2024-01-02", periods=95, freq="D").strftime("%Y-%m-%d").tolist()
        df = pd.DataFrame({
            "timestamp": dates,
            "electricity_kwh": np.random.uniform(1000, 2000, 100),
        })
        report = validate_dataframe(df)
        assert report.duplicate_timestamps >= 4

    def test_negative_values_detected(self):
        from src.data.validation import validate_dataframe
        df = pd.DataFrame({
            "timestamp": pd.date_range("2024-01-01", periods=10, freq="D"),
            "electricity_kwh": [-100, 200, 300, 400, 500, 600, 700, 800, 900, 1000],
        })
        report = validate_dataframe(df)
        assert "electricity_kwh" in report.negative_counts

    def test_data_quality_score_range(self):
        from src.data.validation import validate_dataframe
        df = pd.DataFrame({
            "timestamp": pd.date_range("2024-01-01", periods=50, freq="D"),
            "electricity_kwh": np.random.uniform(10000, 15000, 50),
        })
        report = validate_dataframe(df)
        assert 0 <= report.data_quality_score <= 100

    def test_cleaning_removes_negatives(self):
        from src.data.validation import validate_dataframe, apply_cleaning
        df = pd.DataFrame({
            "timestamp": pd.date_range("2024-01-01", periods=10, freq="D"),
            "electricity_kwh": [-100, 200, 300, 400, 500, 600, 700, 800, 900, 1000],
        })
        report = validate_dataframe(df)
        cleaned = apply_cleaning(df, report)
        assert (cleaned["electricity_kwh"] >= 0).all()


class TestPreprocessing:
    def test_adds_time_features(self):
        from src.data.preprocessing import preprocess
        df = pd.DataFrame({
            "timestamp": pd.date_range("2024-01-01", periods=30, freq="D"),
            "electricity_kwh": np.random.uniform(10000, 15000, 30),
        })
        result = preprocess(df)
        assert "day_of_week" in result.columns
        assert "month" in result.columns
        assert "is_weekend" in result.columns
        assert "season" in result.columns

    def test_adds_derived_features(self):
        from src.data.preprocessing import preprocess
        df = pd.DataFrame({
            "timestamp":       pd.date_range("2024-01-01", periods=30, freq="D"),
            "electricity_kwh": np.random.uniform(10000, 15000, 30),
            "water_kl":        np.random.uniform(100, 200, 30),
            "occupancy":       np.random.randint(500, 2000, 30),
        })
        result = preprocess(df)
        assert "elec_per_occupant" in result.columns
        assert "water_per_occupant" in result.columns
        assert "elec_7d_avg" in result.columns

    def test_time_split_chronological(self):
        from src.data.preprocessing import time_split
        df = pd.DataFrame({"x": range(100)})
        train, test = time_split(df)
        assert len(train) == 80
        assert len(test) == 20
        assert train.index.max() < test.index.min()


class TestCSVParsing:
    def test_csv_roundtrip(self):
        from src.data.synthetic_data import generate_synthetic_dataset
        from src.data.loader import load_uploaded_file
        df = generate_synthetic_dataset(days=100, save=False)
        csv_bytes = df.to_csv(index=False).encode("utf-8")
        loaded, report = load_uploaded_file(csv_bytes, "test.csv")
        assert loaded is not None
        assert len(loaded) == 100

    def test_excel_parsing(self):
        from src.data.synthetic_data import generate_synthetic_dataset
        from src.data.loader import load_uploaded_file
        df = generate_synthetic_dataset(days=50, save=False)
        buf = io.BytesIO()
        df.to_excel(buf, index=False)
        loaded, report = load_uploaded_file(buf.getvalue(), "test.xlsx")
        assert loaded is not None
        assert len(loaded) == 50

    def test_unsupported_format_returns_none(self):
        from src.data.loader import load_uploaded_file
        result, report = load_uploaded_file(b"some data", "file.json")
        assert result is None
        assert len(report.errors) > 0

    def test_empty_file_returns_none(self):
        from src.data.loader import load_uploaded_file
        result, report = load_uploaded_file(b"", "empty.csv")
        assert result is None or len(result) == 0


class TestFeatureEngineering:
    def _get_df(self, n=100):
        from src.data.synthetic_data import generate_synthetic_dataset
        from src.data.preprocessing import preprocess
        raw = generate_synthetic_dataset(days=n, save=False)
        return preprocess(raw)

    def test_energy_features(self):
        from src.features.feature_engineering import build_energy_features
        df = self._get_df()
        X, y, feat_names = build_energy_features(df)
        assert len(X) > 0
        assert len(y) == len(X)
        assert len(feat_names) > 0

    def test_water_features(self):
        from src.features.feature_engineering import build_water_features
        df = self._get_df()
        X, y, feat_names = build_water_features(df)
        assert len(X) > 0

    def test_anomaly_features(self):
        from src.features.feature_engineering import build_anomaly_features
        df = self._get_df()
        X, feat_names = build_anomaly_features(df)
        assert len(X) > 0
        assert len(feat_names) > 0

    def test_forecast_features(self):
        from src.features.feature_engineering import build_forecast_features
        df = self._get_df()
        future = build_forecast_features(df, horizon_days=7)
        assert len(future) == 7
        assert "timestamp" in future.columns
