"""TowerIQ — Data Management & Quality Dashboard"""
import sys, os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import streamlit as st
import pandas as pd
import io

st.set_page_config(page_title="TowerIQ — Data Management", page_icon="🗄️", layout="wide")

from src.data.synthetic_data import generate_sample_template
from src.utils.helpers import dataframe_to_csv_bytes, dataframe_to_excel_bytes
from src.utils.config import COLORS, STANDARD_COLUMNS

NAVY  = COLORS["primary"]
BLUE  = COLORS["secondary"]
GREEN = COLORS["success"]
RED   = COLORS["danger"]
AMBER = COLORS["warning"]

st.markdown("""
<style>
.kpi-card{background:white;border:1px solid #e2e8f0;border-radius:8px;padding:1rem;text-align:center;margin-bottom:0.5rem}
.kpi-label{font-size:0.75rem;color:#64748b;text-transform:uppercase;font-weight:600}
.kpi-value{font-size:1.6rem;font-weight:700;color:#1e293b}
.alert-warning{background:#fffbeb;border:1px solid #f59e0b;border-radius:6px;padding:0.75rem 1rem;color:#92400e;font-size:0.9rem;margin-bottom:0.5rem}
.alert-info{background:#eff6ff;border:1px solid #3b82f6;border-radius:6px;padding:0.75rem 1rem;color:#1e40af;font-size:0.9rem;margin-bottom:0.5rem}
.alert-success{background:#f0fdf4;border:1px solid #22c55e;border-radius:6px;padding:0.75rem 1rem;color:#14532d;font-size:0.9rem;margin-bottom:0.5rem}
.alert-danger{background:#fef2f2;border:1px solid #ef4444;border-radius:6px;padding:0.75rem 1rem;color:#991b1b;font-size:0.9rem;margin-bottom:0.5rem}
</style>
""", unsafe_allow_html=True)


def render():
    st.markdown("# 🗄️ Data Management")

    tabs = st.tabs(["📊 Data Quality", "📋 Data Preview", "⬇️ Exports & Templates", "🗃️ Database History"])

    # ------------------------------------------------------------------ Tab 1: Data Quality
    with tabs[0]:
        st.markdown("### Data Quality Assessment")

        vr = st.session_state.get("validation_report")
        df = st.session_state.get("df")

        if vr is None or df is None:
            st.info("Load data first to see quality assessment.")
            return

        # DQS gauge
        dqs = vr.data_quality_score
        dqs_color = GREEN if dqs >= 80 else (AMBER if dqs >= 60 else RED)
        import plotly.graph_objects as go
        fig = go.Figure(go.Indicator(
            mode="gauge+number",
            value=dqs,
            domain={"x":[0,1],"y":[0,1]},
            title={"text":"Data Quality Score","font":{"size":14,"color":NAVY}},
            number={"font":{"size":40,"color":dqs_color},"suffix":"/100"},
            gauge={
                "axis":{"range":[0,100]},
                "bar":{"color":dqs_color,"thickness":0.3},
                "steps":[
                    {"range":[0,60],"color":"#fef2f2"},
                    {"range":[60,80],"color":"#fffbeb"},
                    {"range":[80,100],"color":"#f0fdf4"},
                ],
            },
        ))
        fig.update_layout(height=250,margin=dict(l=30,r=30,t=50,b=10),
                           paper_bgcolor="white")

        col1, col2 = st.columns([1,2])
        with col1:
            st.plotly_chart(fig, use_container_width=True, config={"displayModeBar":False})
        with col2:
            st.markdown(f"**Rows:** {vr.row_count:,}")
            st.markdown(f"**Columns:** {vr.column_count}")
            st.markdown(f"**Date Range:** {vr.date_range[0].strftime('%Y-%m-%d') if vr.date_range else '—'} to {vr.date_range[1].strftime('%Y-%m-%d') if vr.date_range else '—'}")
            st.markdown(f"**Duplicate Timestamps:** {vr.duplicate_timestamps}")
            st.markdown(f"**Timestamp Gaps:** {vr.timestamp_gaps}")
            st.markdown(f"**ML-Ready:** {'✅ Yes' if vr.sufficient_for_ml else '❌ No'}")

        # Issues
        if vr.errors:
            for e in vr.errors:
                st.markdown(f'<div class="alert-danger">❌ {e}</div>', unsafe_allow_html=True)
        if vr.warnings:
            for w in vr.warnings:
                st.markdown(f'<div class="alert-warning">⚠️ {w}</div>', unsafe_allow_html=True)
        if vr.infos:
            for i in vr.infos:
                st.markdown(f'<div class="alert-info">ℹ️ {i}</div>', unsafe_allow_html=True)
        if not vr.errors and not vr.warnings:
            st.markdown('<div class="alert-success">✅ Data quality checks passed.</div>', unsafe_allow_html=True)

        # Missing values
        if vr.missing_value_summary:
            st.markdown("**Missing Value Summary:**")
            mv_df = pd.DataFrame(list(vr.missing_value_summary.items()),
                                  columns=["Column","Missing %"])
            mv_df = mv_df.sort_values("Missing %", ascending=False)
            st.dataframe(mv_df, hide_index=True, use_container_width=True)

        # Negative values
        if vr.negative_counts:
            st.markdown("**Negative Values (clipped to 0):**")
            neg_df = pd.DataFrame(list(vr.negative_counts.items()),
                                   columns=["Column","Count"])
            st.dataframe(neg_df, hide_index=True, use_container_width=True)

    # ------------------------------------------------------------------ Tab 2: Data Preview
    with tabs[1]:
        df = st.session_state.get("df")
        if df is None:
            st.info("No data loaded.")
        else:
            st.markdown(f"### Dataset Preview  ({len(df):,} rows × {len(df.columns)} columns)")
            st.dataframe(df.head(100), use_container_width=True, height=400)
            st.markdown("**Descriptive Statistics:**")
            st.dataframe(df.describe().round(2), use_container_width=True)

    # ------------------------------------------------------------------ Tab 3: Exports & Templates
    with tabs[2]:
        st.markdown("### Downloads & Templates")

        df = st.session_state.get("df")
        if df is not None:
            st.markdown("#### Export Current Dataset")
            col1, col2, col3 = st.columns(3)
            with col1:
                st.download_button(
                    "⬇️ Download CSV",
                    data=dataframe_to_csv_bytes(df),
                    file_name="toweriq_dataset.csv",
                    mime="text/csv",
                )
            with col2:
                res = st.session_state.get("analysis_results", {})
                ea  = res.get("energy_analytics")
                wa  = res.get("water_analytics")
                sheets = {"Building Data": df}
                if ea and len(ea.monthly_summary) > 0:
                    sheets["Monthly Energy"] = ea.monthly_summary
                if wa and len(wa.monthly_summary) > 0:
                    sheets["Monthly Water"] = wa.monthly_summary
                st.download_button(
                    "⬇️ Download Analytics Excel",
                    data=dataframe_to_excel_bytes(sheets),
                    file_name="toweriq_analytics.xlsx",
                    mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
                )

        st.markdown("#### Sample Upload Template")
        st.markdown(
            '<div class="alert-info">Use this template to format your own data for upload. '
            'Column names must match the standard schema.</div>',
            unsafe_allow_html=True,
        )

        tpl = generate_sample_template()
        st.dataframe(tpl, hide_index=True, use_container_width=True)

        col_t1, col_t2 = st.columns(2)
        with col_t1:
            st.download_button(
                "⬇️ Download Template CSV",
                data=dataframe_to_csv_bytes(tpl),
                file_name="toweriq_template.csv",
                mime="text/csv",
            )
        with col_t2:
            st.download_button(
                "⬇️ Download Template Excel",
                data=dataframe_to_excel_bytes({"Template": tpl}),
                file_name="toweriq_template.xlsx",
                mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
            )

        st.markdown("#### Required Column Schema")
        schema = pd.DataFrame([
            {"Column": "timestamp",          "Type": "datetime",  "Required": "Yes", "Description": "Date/time of observation (YYYY-MM-DD)"},
            {"Column": "electricity_kwh",    "Type": "float",     "Required": "Yes", "Description": "Daily electricity consumption (kWh)"},
            {"Column": "water_kl",           "Type": "float",     "Required": "No",  "Description": "Daily water consumption (kilolitres)"},
            {"Column": "hvac_kwh",           "Type": "float",     "Required": "No",  "Description": "HVAC energy consumption (kWh)"},
            {"Column": "hvac_hours",         "Type": "float",     "Required": "No",  "Description": "HVAC operating hours"},
            {"Column": "indoor_temp_c",      "Type": "float",     "Required": "No",  "Description": "Average indoor temperature (°C)"},
            {"Column": "outdoor_temp_c",     "Type": "float",     "Required": "No",  "Description": "Average outdoor temperature (°C)"},
            {"Column": "humidity_pct",       "Type": "float",     "Required": "No",  "Description": "Average humidity (%)"},
            {"Column": "occupancy",          "Type": "integer",   "Required": "No",  "Description": "Building occupancy (persons)"},
            {"Column": "operating_hours",    "Type": "float",     "Required": "No",  "Description": "Building operating hours"},
            {"Column": "equipment_load_kw",  "Type": "float",     "Required": "No",  "Description": "Equipment electrical load (kW)"},
            {"Column": "peak_demand_kva",    "Type": "float",     "Required": "No",  "Description": "Peak demand (kVA)"},
            {"Column": "electricity_tariff", "Type": "float",     "Required": "No",  "Description": "Electricity tariff (₹/kWh)"},
            {"Column": "water_tariff",       "Type": "float",     "Required": "No",  "Description": "Water tariff (₹/KL)"},
        ])
        st.dataframe(schema, hide_index=True, use_container_width=True)

    # ------------------------------------------------------------------ Tab 4: DB History
    with tabs[3]:
        st.markdown("### Database History")
        try:
            from src.database.db import get_dataset_history, get_report_history
            ds_hist = get_dataset_history()
            if len(ds_hist) > 0:
                st.markdown("**Recent Datasets:**")
                st.dataframe(ds_hist, hide_index=True, use_container_width=True)
            else:
                st.info("No dataset records in database yet. Run analysis to persist results.")

            rp_hist = get_report_history()
            if len(rp_hist) > 0:
                st.markdown("**Recent Reports:**")
                st.dataframe(rp_hist, hide_index=True, use_container_width=True)
        except Exception as exc:
            st.warning(f"Database not available: {exc}")


render()
