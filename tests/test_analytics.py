"""
TowerIQ — Tests: Analytics, Scoring, Recommendations, Cost
"""

import os
import sys
import pytest
import numpy as np
import pandas as pd

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))


def _get_df(n=200):
    from src.data.synthetic_data import generate_synthetic_dataset
    from src.data.preprocessing import preprocess
    return preprocess(generate_synthetic_dataset(days=n, save=False))


class TestEnergyAnalytics:
    def test_computes_basic_kpis(self):
        from src.analytics.energy_analytics import compute_energy_analytics
        df = _get_df()
        ea = compute_energy_analytics(df)
        assert ea.total_kwh > 0
        assert ea.avg_daily_kwh > 0
        assert ea.estimated_cost > 0

    def test_hvac_pct_in_range(self):
        from src.analytics.energy_analytics import compute_energy_analytics
        df = _get_df()
        ea = compute_energy_analytics(df)
        assert 0 <= ea.hvac_pct <= 100

    def test_monthly_summary_shape(self):
        from src.analytics.energy_analytics import compute_energy_analytics
        df = _get_df()
        ea = compute_energy_analytics(df)
        assert len(ea.monthly_summary) > 0
        assert "total_kwh" in ea.monthly_summary.columns

    def test_period_comparison_with_enough_data(self):
        from src.analytics.energy_analytics import compute_energy_analytics
        df = _get_df(100)
        ea = compute_energy_analytics(df)
        assert ea.period_comparison is not None

    def test_empty_df_returns_zero_kpis(self):
        from src.analytics.energy_analytics import compute_energy_analytics
        df = pd.DataFrame()
        ea = compute_energy_analytics(df)
        assert ea.total_kwh == 0


class TestWaterAnalytics:
    def test_computes_kpis(self):
        from src.analytics.water_analytics import compute_water_analytics
        df = _get_df()
        wa = compute_water_analytics(df)
        assert wa.total_kl > 0
        assert wa.avg_daily_kl > 0

    def test_missing_water_column(self):
        from src.analytics.water_analytics import compute_water_analytics
        df = _get_df()
        df = df.drop(columns=["water_kl"])
        wa = compute_water_analytics(df)
        assert wa.total_kl == 0


class TestHVACAnalytics:
    def test_computes_hvac_kpis(self):
        from src.analytics.hvac_analytics import compute_hvac_analytics
        df = _get_df()
        hv = compute_hvac_analytics(df)
        assert hv.total_hvac_kwh > 0
        assert 0 <= hv.hvac_share_pct <= 100

    def test_efficiency_flags_list(self):
        from src.analytics.hvac_analytics import compute_hvac_analytics
        df = _get_df()
        hv = compute_hvac_analytics(df)
        assert isinstance(hv.efficiency_flags, list)


class TestEfficiencyScoring:
    def test_overall_in_range(self):
        from src.analytics.efficiency_scoring import compute_efficiency_score
        df = _get_df()
        score = compute_efficiency_score(df)
        assert 0 <= score.overall <= 100

    def test_sub_scores_in_range(self):
        from src.analytics.efficiency_scoring import compute_efficiency_score
        df = _get_df()
        score = compute_efficiency_score(df)
        for s in [score.energy_score, score.water_score, score.hvac_score, score.operational_score]:
            assert 0 <= s <= 100

    def test_label_assigned(self):
        from src.analytics.efficiency_scoring import compute_efficiency_score
        df = _get_df()
        score = compute_efficiency_score(df)
        assert score.label in ["Excellent","Good","Moderate","Poor","Critical"]

    def test_custom_weights(self):
        from src.analytics.efficiency_scoring import compute_efficiency_score
        df = _get_df()
        weights = {"energy": 0.5, "water": 0.2, "hvac": 0.2, "operational": 0.1}
        score = compute_efficiency_score(df, weights=weights)
        assert 0 <= score.overall <= 100

    def test_explanations_populated(self):
        from src.analytics.efficiency_scoring import compute_efficiency_score
        df = _get_df()
        score = compute_efficiency_score(df)
        assert len(score.explanations) > 0


class TestCostCalculation:
    def test_costs_positive(self):
        from src.analytics.cost_calculation import compute_cost_summary
        df = _get_df()
        cost = compute_cost_summary(df)
        assert cost.total_electricity_cost > 0
        assert cost.total_resource_cost >= cost.total_electricity_cost

    def test_savings_estimate(self):
        from src.analytics.cost_calculation import estimate_savings
        savings = estimate_savings(
            baseline_consumption=12000,
            reduction_pct=0.15,
            unit="kWh",
            tariff=8.5,
            days_per_year=250,
            recommendation_title="Test",
            category="Energy",
        )
        expected = 12000 * 0.15 * 8.5 * 250
        assert abs(savings.annual_saving - expected) < 1
        assert savings.formula != ""
        assert savings.assumptions != ""


class TestRecommendations:
    def test_generates_recommendations(self):
        from src.recommendations.recommendation_engine import generate_recommendations
        from src.models.anomaly_detection import detect_anomalies
        from src.analytics.energy_analytics import compute_energy_analytics
        from src.analytics.water_analytics import compute_water_analytics
        from src.analytics.hvac_analytics import compute_hvac_analytics
        from src.analytics.efficiency_scoring import compute_efficiency_score

        df = _get_df()
        anom = detect_anomalies(df)
        ea   = compute_energy_analytics(df)
        wa   = compute_water_analytics(df)
        hv   = compute_hvac_analytics(df)
        eff  = compute_efficiency_score(df)

        recs = generate_recommendations(df, anom, ea, wa, hv, eff)
        assert isinstance(recs, list)
        assert len(recs) > 0

    def test_recommendations_have_required_fields(self):
        from src.recommendations.recommendation_engine import generate_recommendations
        from src.models.anomaly_detection import detect_anomalies
        from src.analytics.energy_analytics import compute_energy_analytics
        from src.analytics.water_analytics import compute_water_analytics
        from src.analytics.hvac_analytics import compute_hvac_analytics
        from src.analytics.efficiency_scoring import compute_efficiency_score

        df = _get_df()
        recs = generate_recommendations(
            df, detect_anomalies(df), compute_energy_analytics(df),
            compute_water_analytics(df), compute_hvac_analytics(df),
            compute_efficiency_score(df),
        )
        for rec in recs:
            assert rec.title != ""
            assert rec.category in ["Energy","HVAC","Water","Operational"]
            assert rec.priority in ["High","Medium","Low"]
            assert rec.annual_saving >= 0
            assert rec.savings_formula != ""

    def test_recommendations_sorted_by_rank(self):
        from src.recommendations.recommendation_engine import generate_recommendations
        from src.models.anomaly_detection import detect_anomalies
        from src.analytics.energy_analytics import compute_energy_analytics
        from src.analytics.water_analytics import compute_water_analytics
        from src.analytics.hvac_analytics import compute_hvac_analytics
        from src.analytics.efficiency_scoring import compute_efficiency_score

        df = _get_df()
        recs = generate_recommendations(
            df, detect_anomalies(df), compute_energy_analytics(df),
            compute_water_analytics(df), compute_hvac_analytics(df),
            compute_efficiency_score(df),
        )
        if len(recs) >= 2:
            assert recs[0].rank_score >= recs[-1].rank_score
