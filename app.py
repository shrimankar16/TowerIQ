"""
TowerIQ — Main Application Entry Point
Commercial Tower Efficiency Intelligence & Optimization Platform

Run with:
    streamlit run app.py
"""

import logging
import os
import sys

# Ensure src is importable
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import streamlit as st
import pandas as pd

from src.utils.config import APP_NAME, APP_SUBTITLE, APP_VERSION, COLORS
from src.utils.helpers import setup_logging, ensure_dir
from src.utils.config import DEMO_DATA_DIR, MODELS_DIR, DATA_DIR

# ---------------------------------------------------------------------------
# Logging
# ---------------------------------------------------------------------------
setup_logging(logging.INFO)
logger = logging.getLogger(__name__)

# ---------------------------------------------------------------------------
# Ensure required directories exist
# ---------------------------------------------------------------------------
for d in [DEMO_DATA_DIR, MODELS_DIR, DATA_DIR,
          os.path.join(DATA_DIR, "templates")]:
    ensure_dir(d)

# ---------------------------------------------------------------------------
# Streamlit page configuration (must be first st call)
# ---------------------------------------------------------------------------
st.set_page_config(
    page_title=f"{APP_NAME} — {APP_SUBTITLE}",
    page_icon="🏢",
    layout="wide",
    initial_sidebar_state="expanded",
    menu_items={
        "Get Help": None,
        "Report a bug": None,
        "About": f"**{APP_NAME} v{APP_VERSION}**\n\n{APP_SUBTITLE}\n\nYantrayuv Assignment",
    },
)

# ---------------------------------------------------------------------------
# Global CSS
# ---------------------------------------------------------------------------
st.markdown("""
<style>
    .main .block-container { padding-top: 1.5rem; padding-bottom: 2rem; max-width: 1400px; }
    [data-testid="stSidebar"] { background-color: #1e3a5f; }
    [data-testid="stSidebar"] .stMarkdown,
    [data-testid="stSidebar"] label,
    [data-testid="stSidebar"] p { color: #e2e8f0 !important; }
    [data-testid="stSidebar"] h1,
    [data-testid="stSidebar"] h2,
    [data-testid="stSidebar"] h3 { color: #ffffff !important; }
    .kpi-card {
        background: white; border: 1px solid #e2e8f0; border-radius: 8px;
        padding: 1.2rem 1rem; text-align: center;
        box-shadow: 0 1px 3px rgba(0,0,0,0.08); margin-bottom: 0.5rem;
    }
    .kpi-label { font-size: 0.75rem; color: #64748b; text-transform: uppercase; letter-spacing: 0.05em; font-weight: 600; }
    .kpi-value { font-size: 1.8rem; font-weight: 700; color: #1e293b; line-height: 1.2; margin: 0.3rem 0; }
    .kpi-delta { font-size: 0.8rem; }
    .kpi-delta.positive { color: #16a34a; }
    .kpi-delta.negative { color: #dc2626; }
    .kpi-delta.neutral  { color: #64748b; }
    .section-header { border-left: 4px solid #2563eb; padding-left: 0.75rem; margin: 1.5rem 0 1rem 0; color: #1e3a5f; font-weight: 700; }
    .alert-warning { background: #fffbeb; border: 1px solid #f59e0b; border-radius: 6px; padding: 0.75rem 1rem; color: #92400e; font-size: 0.9rem; }
    .alert-info { background: #eff6ff; border: 1px solid #3b82f6; border-radius: 6px; padding: 0.75rem 1rem; color: #1e40af; font-size: 0.9rem; }
    .alert-success { background: #f0fdf4; border: 1px solid #22c55e; border-radius: 6px; padding: 0.75rem 1rem; color: #14532d; font-size: 0.9rem; }
    .alert-danger { background: #fef2f2; border: 1px solid #ef4444; border-radius: 6px; padding: 0.75rem 1rem; color: #991b1b; font-size: 0.9rem; }
    .score-badge { display: inline-block; padding: 0.5rem 1.5rem; border-radius: 50px; font-weight: 700; font-size: 1.1rem; letter-spacing: 0.05em; }
    #MainMenu { visibility: hidden; }
    footer { visibility: hidden; }
    .synthetic-banner { background: linear-gradient(135deg, #1e3a5f 0%, #2563eb 100%); color: white; padding: 0.6rem 1rem; border-radius: 6px; font-size: 0.85rem; margin-bottom: 1rem; font-weight: 500; }
</style>
""", unsafe_allow_html=True)

# ---------------------------------------------------------------------------
# Session state initialisation
# ---------------------------------------------------------------------------
defaults = {
    "data_loaded":        False,
    "df":                 None,
    "data_source":        "demo",
    "analysis_results":   {},
    "validation_report":  None,
    "building_config": {
        "name":              "Meridian Commercial Tower",
        "floors":            25,
        "area_sqft":         400_000,
        "peak_occupancy":    2500,
        "electricity_tariff":8.5,
        "water_tariff":      45.0,
        "demand_charge":     350.0,
    },
}
for k, v in defaults.items():
    if k not in st.session_state:
        st.session_state[k] = v


# ---------------------------------------------------------------------------
# Full analysis pipeline
# ---------------------------------------------------------------------------
def run_full_analysis():
    """Execute the complete ML + analytics pipeline and cache results."""
    df = st.session_state.get("df")
    if df is None:
        st.warning("Load data first.")
        return

    cfg     = st.session_state["building_config"]
    results = {}
    progress = st.sidebar.progress(0, "Running analysis…")

    try:
        from src.models.energy_prediction   import train_energy_model
        from src.models.water_prediction    import train_water_model
        from src.models.anomaly_detection   import detect_anomalies
        from src.analytics.energy_analytics import compute_energy_analytics
        from src.analytics.water_analytics  import compute_water_analytics
        from src.analytics.hvac_analytics   import compute_hvac_analytics
        from src.analytics.efficiency_scoring import compute_efficiency_score
        from src.analytics.cost_calculation import compute_cost_summary
        from src.recommendations.recommendation_engine import generate_recommendations

        progress.progress(10, "Training energy model…")
        results["energy_model"] = train_energy_model(df)

        progress.progress(25, "Training water model…")
        results["water_model"] = train_water_model(df)

        progress.progress(40, "Detecting anomalies…")
        results["anomaly_result"] = detect_anomalies(df)

        progress.progress(55, "Computing energy analytics…")
        results["energy_analytics"] = compute_energy_analytics(
            df, cfg["electricity_tariff"], cfg["area_sqft"]
        )

        progress.progress(65, "Computing water analytics…")
        results["water_analytics"] = compute_water_analytics(df, cfg["water_tariff"])

        progress.progress(72, "Computing HVAC analytics…")
        results["hvac_analytics"] = compute_hvac_analytics(df)

        progress.progress(80, "Scoring efficiency…")
        results["efficiency_score"] = compute_efficiency_score(df)

        progress.progress(87, "Calculating costs…")
        results["cost_summary"] = compute_cost_summary(
            df, cfg["electricity_tariff"], cfg["water_tariff"], cfg["demand_charge"]
        )

        progress.progress(93, "Generating recommendations…")
        results["recommendations"] = generate_recommendations(
            df,
            results["anomaly_result"],
            results["energy_analytics"],
            results["water_analytics"],
            results["hvac_analytics"],
            results["efficiency_score"],
            cfg["electricity_tariff"],
            cfg["water_tariff"],
        )

        progress.progress(100, "Complete ✓")
        st.session_state["analysis_results"] = results
        st.sidebar.success("Analysis complete ✓")

        # Persist to database (non-fatal)
        try:
            from src.database.db import (
                save_dataset_record, save_anomaly_records, save_efficiency_score
            )
            vr  = st.session_state.get("validation_report")
            dqs = vr.data_quality_score if vr else 100.0
            ds_id = save_dataset_record(
                name=cfg["name"],
                source=st.session_state.get("data_source", "demo"),
                df=df, data_quality=dqs,
            )
            if ds_id > 0:
                save_anomaly_records(ds_id, results["anomaly_result"].anomaly_df)
                save_efficiency_score(ds_id, results["efficiency_score"])
        except Exception:
            pass

    except Exception as exc:
        st.sidebar.error(f"Analysis error: {exc}")
        logger.exception("Analysis pipeline error: %s", exc)
    finally:
        progress.empty()


# ---------------------------------------------------------------------------
# Sidebar — Building configuration and data loading
# ---------------------------------------------------------------------------
with st.sidebar:
    st.markdown("## 🏢 TowerIQ")
    st.markdown(f"*{APP_SUBTITLE}*")
    st.markdown("---")

    st.markdown("### Building Configuration")
    cfg = st.session_state["building_config"]

    cfg["name"]           = st.text_input("Building Name", value=cfg["name"])
    cfg["floors"]         = st.number_input("Floors", min_value=1, max_value=200, value=cfg["floors"])
    cfg["area_sqft"]      = st.number_input("Floor Area (sq ft)", min_value=1000,
                                             max_value=5_000_000, value=cfg["area_sqft"], step=1000)
    cfg["peak_occupancy"] = st.number_input("Peak Occupancy", min_value=1,
                                             max_value=50_000, value=cfg["peak_occupancy"])

    st.markdown("### Tariff Settings")
    cfg["electricity_tariff"] = st.number_input(
        "Electricity (₹/kWh)", min_value=0.1, max_value=50.0,
        value=cfg["electricity_tariff"], step=0.1, format="%.2f"
    )
    cfg["water_tariff"] = st.number_input(
        "Water (₹/KL)", min_value=1.0, max_value=500.0,
        value=cfg["water_tariff"], step=1.0
    )
    st.session_state["building_config"] = cfg

    st.markdown("---")
    st.markdown("### Data Source")
    mode = st.radio("Select Mode", ["Demo (Synthetic)", "Upload Data"], key="data_mode")

    if mode == "Demo (Synthetic)":
        if st.button("▶ Load Demo Data", type="primary", use_container_width=True):
            with st.spinner("Generating synthetic building data…"):
                from src.data.loader import load_demo_data
                df, report = load_demo_data()
                st.session_state["df"]                = df
                st.session_state["validation_report"] = report
                st.session_state["data_source"]       = "demo"
                st.session_state["data_loaded"]       = True
                st.session_state["analysis_results"]  = {}
            st.success("Demo data loaded ✓")
            st.rerun()
    else:
        uploaded = st.file_uploader(
            "Upload CSV or Excel", type=["csv", "xlsx", "xls"],
            help="Upload your building consumption data",
        )
        if uploaded is not None:
            if st.button("▶ Process Upload", type="primary", use_container_width=True):
                with st.spinner("Processing uploaded file…"):
                    from src.data.loader import load_uploaded_file
                    df, report = load_uploaded_file(uploaded.read(), uploaded.name)
                if df is not None:
                    st.session_state["df"]                = df
                    st.session_state["validation_report"] = report
                    st.session_state["data_source"]       = "upload"
                    st.session_state["data_loaded"]       = True
                    st.session_state["analysis_results"]  = {}
                    st.success(f"File loaded: {len(df)} rows ✓")
                    st.rerun()
                else:
                    st.error("Failed to load file. Check format.")
                    for e in report.errors:
                        st.error(e)

    if st.session_state["data_loaded"]:
        st.markdown("---")
        if st.button("🔬 Run Full Analysis", type="primary", use_container_width=True):
            run_full_analysis()

    st.markdown("---")
    st.markdown(
        f"<div style='color:#94a3b8;font-size:0.75rem;text-align:center'>"
        f"TowerIQ v{APP_VERSION}<br/>Yantrayuv Assignment</div>",
        unsafe_allow_html=True,
    )


# ---------------------------------------------------------------------------
# Main page content
# ---------------------------------------------------------------------------
st.markdown("# 🏢 TowerIQ")
st.markdown(f"### {APP_SUBTITLE}")

if not st.session_state["data_loaded"]:
    st.markdown("""
    <div class="alert-info">
    <b>Welcome to TowerIQ</b> — Use the sidebar to load the demo dataset or upload your own building data,
    then click <b>Run Full Analysis</b> to see the full intelligence platform in action.
    </div>
    """, unsafe_allow_html=True)

    col1, col2, col3 = st.columns(3)
    with col1:
        st.markdown("""
        **📊 What TowerIQ Does**
        - Analyses electricity, water, and HVAC data
        - Detects anomalous consumption patterns
        - Scores building efficiency (0–100)
        - Generates actionable recommendations
        - Estimates cost savings
        """)
    with col2:
        st.markdown("""
        **🤖 ML Models Used**
        - Random Forest & Gradient Boosting (prediction)
        - Isolation Forest (anomaly detection)
        - Time-aware validation
        - Feature importance analysis
        """)
    with col3:
        st.markdown("""
        **📋 Reports & Exports**
        - Downloadable PDF efficiency report
        - Excel analytics export
        - CSV dataset export
        - Anomaly report
        """)

    st.markdown("---")
    st.info("👈 Start by loading the **Demo Data** in the sidebar, then click **Run Full Analysis**.")

else:
    df      = st.session_state["df"]
    results = st.session_state.get("analysis_results", {})

    if st.session_state["data_source"] == "demo":
        st.markdown(
            '<div class="synthetic-banner">ℹ️ <b>SYNTHETIC DEMONSTRATION DATA</b> — '
            'All values shown are computer-generated for demonstration only. '
            'Not real building measurements.</div>',
            unsafe_allow_html=True,
        )

    if not results:
        st.info("Data loaded ✓  —  Click **Run Full Analysis** in the sidebar to generate ML results.")
    else:
        from pages._1_executive_overview import render
        render(df, results, st.session_state["building_config"])
