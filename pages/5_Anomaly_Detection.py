"""TowerIQ — Anomaly Detection Dashboard"""
import sys, os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import streamlit as st
import pandas as pd
import plotly.graph_objects as go

st.set_page_config(page_title="TowerIQ — Anomaly Detection", page_icon="🚨", layout="wide")

from src.utils.charts import anomaly_timeline, bar_chart, pie_chart
from src.utils.config import COLORS
from src.utils.helpers import dataframe_to_csv_bytes

RED   = COLORS["danger"]
AMBER = COLORS["warning"]
GREEN = COLORS["success"]
BLUE  = COLORS["secondary"]
NAVY  = COLORS["primary"]

SEVERITY_COLORS = {
    "Critical": RED,
    "High":     AMBER,
    "Medium":   "#f59e0b",
    "Low":      "#6b7280",
    "Normal":   "#94a3b8",
}

st.markdown("""
<style>
.kpi-card{background:white;border:1px solid #e2e8f0;border-radius:8px;padding:1rem;text-align:center;margin-bottom:0.5rem}
.kpi-label{font-size:0.75rem;color:#64748b;text-transform:uppercase;font-weight:600}
.kpi-value{font-size:1.6rem;font-weight:700;color:#1e293b}
.alert-danger{background:#fef2f2;border:1px solid #ef4444;border-radius:6px;padding:0.75rem 1rem;color:#991b1b;font-size:0.9rem;margin-bottom:0.5rem}
.alert-info{background:#eff6ff;border:1px solid #3b82f6;border-radius:6px;padding:0.75rem 1rem;color:#1e40af;font-size:0.9rem;margin-bottom:0.5rem}
.synthetic-banner{background:linear-gradient(135deg,#1e3a5f,#2563eb);color:white;padding:0.6rem 1rem;border-radius:6px;font-size:0.85rem;margin-bottom:1rem}
</style>
""", unsafe_allow_html=True)


def _kpi(label, value, color="#1e293b"):
    st.markdown(
        f'<div class="kpi-card"><div class="kpi-label">{label}</div>'
        f'<div class="kpi-value" style="color:{color}">{value}</div></div>',
        unsafe_allow_html=True,
    )


def render():
    st.markdown("# 🚨 Anomaly Detection")

    if not st.session_state.get("analysis_results"):
        st.info("Load data and run analysis first.")
        return

    res  = st.session_state["analysis_results"]
    anom = res.get("anomaly_result")

    if anom is None or not anom.trained:
        msg = anom.error_message if anom else "Not run."
        st.warning(f"Anomaly detection not available: {msg}")
        return

    if st.session_state.get("data_source") == "demo":
        st.markdown('<div class="synthetic-banner">ℹ️ SYNTHETIC DATA</div>', unsafe_allow_html=True)

    st.markdown(
        '<div class="alert-info">ℹ️ Anomalies are flagged by Isolation Forest as statistically unusual observations. '
        'They are <b>potential issues requiring investigation</b> — not confirmed faults. '
        'All findings should be verified through physical inspection or sub-meter review.</div>',
        unsafe_allow_html=True,
    )

    # KPIs
    c1,c2,c3,c4,c5 = st.columns(5)
    with c1: _kpi("Total Anomalies",  str(anom.total_anomalies), BLUE)
    with c2: _kpi("Critical",         str(anom.critical_count),  RED)
    with c3: _kpi("High Severity",    str(anom.high_count),      AMBER)
    with c4: _kpi("Medium",           str(anom.medium_count),    "#f59e0b")
    with c5: _kpi("Low",              str(anom.low_count),       "#6b7280")

    if anom.critical_count > 0:
        st.markdown(
            f'<div class="alert-danger">🚨 {anom.critical_count} critical anomalies detected. '
            'These require immediate investigation.</div>',
            unsafe_allow_html=True,
        )

    st.markdown("---")

    # Timeline
    full_df = anom.anomaly_df
    if len(full_df) > 0 and "electricity_kwh" in full_df.columns:
        st.markdown("### Anomaly Timeline")
        st.plotly_chart(
            anomaly_timeline(full_df, "Electricity Consumption — Anomalies Highlighted"),
            use_container_width=True, config={"displayModeBar": False},
        )

    # Distribution charts
    col1, col2 = st.columns(2)
    anoms = anom.anomaly_records

    with col1:
        if len(anoms) > 0 and "anomaly_severity" in anoms.columns:
            sev_counts = anoms["anomaly_severity"].value_counts().reset_index()
            sev_counts.columns = ["Severity", "Count"]
            colors_sev = [SEVERITY_COLORS.get(s, "#6b7280") for s in sev_counts["Severity"]]
            fig = go.Figure(go.Bar(
                x=sev_counts["Severity"], y=sev_counts["Count"],
                marker_color=colors_sev,
            ))
            fig.update_layout(title="Anomalies by Severity", height=320,
                               template="plotly_white", paper_bgcolor="white",
                               margin=dict(l=40,r=20,t=50,b=40))
            st.plotly_chart(fig, use_container_width=True, config={"displayModeBar": False})

    with col2:
        if len(anoms) > 0 and "anomaly_system" in anoms.columns:
            sys_counts = anoms["anomaly_system"].value_counts()
            fig = pie_chart(list(sys_counts.index), list(sys_counts.values),
                            "Anomalies by System", height=320)
            st.plotly_chart(fig, use_container_width=True, config={"displayModeBar": False})

    # Filters and table
    st.markdown("---")
    st.markdown("### Anomaly Records")

    col_f1, col_f2, col_f3 = st.columns(3)
    with col_f1:
        sev_filter = st.multiselect(
            "Severity", ["Critical","High","Medium","Low"],
            default=["Critical","High","Medium","Low"],
        )
    with col_f2:
        sys_opts = list(anoms["anomaly_system"].unique()) if len(anoms) > 0 else []
        sys_filter = st.multiselect("System", sys_opts, default=sys_opts)
    with col_f3:
        if "timestamp" in anoms.columns and len(anoms) > 0:
            ts = pd.to_datetime(anoms["timestamp"])
            min_d, max_d = ts.min().date(), ts.max().date()
            date_range = st.date_input("Date Range", value=(min_d, max_d))
        else:
            date_range = None

    display_df = anoms.copy()
    if sev_filter and "anomaly_severity" in display_df.columns:
        display_df = display_df[display_df["anomaly_severity"].isin(sev_filter)]
    if sys_filter and "anomaly_system" in display_df.columns:
        display_df = display_df[display_df["anomaly_system"].isin(sys_filter)]
    if date_range and len(date_range) == 2 and "timestamp" in display_df.columns:
        display_df["timestamp"] = pd.to_datetime(display_df["timestamp"])
        display_df = display_df[
            (display_df["timestamp"].dt.date >= date_range[0]) &
            (display_df["timestamp"].dt.date <= date_range[1])
        ]

    display_cols = [c for c in [
        "timestamp","anomaly_severity","anomaly_system",
        "electricity_kwh","anomaly_expected","anomaly_deviation_pct",
        "anomaly_explanation",
    ] if c in display_df.columns]

    if len(display_df) > 0:
        st.dataframe(
            display_df[display_cols].rename(columns={
                "timestamp":             "Date/Time",
                "anomaly_severity":      "Severity",
                "anomaly_system":        "System",
                "electricity_kwh":       "Observed (kWh)",
                "anomaly_expected":      "Expected (kWh)",
                "anomaly_deviation_pct": "Deviation %",
                "anomaly_explanation":   "Explanation",
            }),
            hide_index=True, use_container_width=True, height=400,
        )

        st.download_button(
            "⬇️ Download Anomaly Report (CSV)",
            data=dataframe_to_csv_bytes(display_df[display_cols]),
            file_name="anomaly_report.csv",
            mime="text/csv",
        )
    else:
        st.info("No anomalies match the selected filters.")


render()
