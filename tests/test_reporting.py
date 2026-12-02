"""
TowerIQ — Tests: Reporting (PDF, CSV, Excel)
"""

import os
import sys
import pytest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))


def _get_full_results():
    from src.data.synthetic_data import generate_synthetic_dataset
    from src.data.preprocessing import preprocess
    from src.models.energy_prediction import train_energy_model
    from src.models.water_prediction import train_water_model
    from src.models.anomaly_detection import detect_anomalies
    from src.analytics.energy_analytics import compute_energy_analytics
    from src.analytics.water_analytics import compute_water_analytics
    from src.analytics.hvac_analytics import compute_hvac_analytics
    from src.analytics.efficiency_scoring import compute_efficiency_score
    from src.analytics.cost_calculation import compute_cost_summary
    from src.recommendations.recommendation_engine import generate_recommendations

    df = preprocess(generate_synthetic_dataset(days=200, save=False))
    anom = detect_anomalies(df)
    ea   = compute_energy_analytics(df)
    wa   = compute_water_analytics(df)
    hv   = compute_hvac_analytics(df)
    eff  = compute_efficiency_score(df)
    cost = compute_cost_summary(df)
    recs = generate_recommendations(df, anom, ea, wa, hv, eff)
    em   = train_energy_model(df, save_model=False)
    wm   = train_water_model(df, save_model=False)

    return df, anom, ea, wa, hv, eff, cost, recs, em, wm


class TestPDFReport:
    def test_generates_pdf_bytes(self):
        from src.reporting.pdf_report import generate_pdf_report, REPORTLAB_AVAILABLE
        if not REPORTLAB_AVAILABLE:
            pytest.skip("ReportLab not installed")

        df, anom, ea, wa, hv, eff, cost, recs, em, wm = _get_full_results()
        pdf = generate_pdf_report(
            building_name="Test Tower",
            reporting_period="Jan–Dec 2024",
            efficiency_score=eff,
            energy_analytics=ea,
            water_analytics=wa,
            hvac_analytics=hv,
            anomaly_result=anom,
            recommendations=recs,
            cost_summary=cost,
            energy_model=em,
            water_model=wm,
            data_quality_score=95.0,
            is_synthetic=True,
        )
        assert isinstance(pdf, bytes)
        assert len(pdf) > 1000  # Must have actual content
        assert pdf[:4] == b"%PDF"  # Valid PDF header

    def test_reportlab_unavailable_returns_empty(self):
        import src.reporting.pdf_report as rp
        orig = rp.REPORTLAB_AVAILABLE
        rp.REPORTLAB_AVAILABLE = False
        result = rp.generate_pdf_report(
            "T", "P", None, None, None, None, None, [], None, None, None, 100.0
        )
        rp.REPORTLAB_AVAILABLE = orig
        assert result == b""


class TestExportHelpers:
    def test_csv_export(self):
        from src.utils.helpers import dataframe_to_csv_bytes
        import pandas as pd
        df = pd.DataFrame({"a": [1, 2, 3], "b": [4, 5, 6]})
        csv = dataframe_to_csv_bytes(df)
        assert isinstance(csv, bytes)
        assert b"a,b" in csv

    def test_excel_export(self):
        from src.utils.helpers import dataframe_to_excel_bytes
        import pandas as pd
        sheets = {
            "Sheet1": pd.DataFrame({"x": [1, 2, 3]}),
            "Sheet2": pd.DataFrame({"y": [4, 5, 6]}),
        }
        xlsx = dataframe_to_excel_bytes(sheets)
        assert isinstance(xlsx, bytes)
        assert len(xlsx) > 100
        # Verify it's a valid xlsx (zip format)
        assert xlsx[:2] == b"PK"

    def test_excel_sheet_name_truncated(self):
        from src.utils.helpers import dataframe_to_excel_bytes
        import pandas as pd
        sheets = {"A" * 40: pd.DataFrame({"x": [1]})}
        xlsx = dataframe_to_excel_bytes(sheets)
        assert isinstance(xlsx, bytes)
