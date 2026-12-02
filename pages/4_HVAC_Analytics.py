"""TowerIQ — HVAC Analytics Dashboard"""
import sys, os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import streamlit as st
import pandas as pd

st.set_page_config(page_title="TowerIQ — HVAC Analytics", page_icon="❄️", layout="wide")

from src.utils.charts import line_chart, bar_chart, scatter_chart, dual_line_chart, monthly_bar
from src.utils.helpers import fmt_number
from src.utils.config import COLORS

st.markdown("""
<style>
.kpi-card{background:white;border:1px solid #e2e8f0;border-radius:8px;padding:1rem;text-align:center;margin-bottom:0.5rem}
.kpi-label{font-size:0.75rem;color:#64748b;text-transform:uppercase;font-weight:600}
.kpi-value{font-size:1.6rem;font-weight:700;color:#1e293b}
.alert-warning{background:#fffbeb;border:1px solid #f59e0b;border-radius:6px;padding:0.75rem 1rem;color:#92400e;font-size:0.9rem;margin-bottom:0.5rem}
.synthetic-banner{background:linear-gradient(135deg,#1e3a5f,#2563eb);color:white;padding:0.6rem 1rem;border-radius:6px;font-size:0.85rem;margin-bottom:1rem}
</style>
""", unsafe_allow_html=True)

NAVY  = COLORS["primary"]
BLUE  = COLORS["secondary"]
AMBER = COLORS["warning"]
RED   = COLORS["danger"]


def _kpi(label, value):
    st.markdown(
        f'<div class="kpi-card"><div class="kpi-label">{label}</div>'
        f'<div class="kpi-value">{value}</div></div>',
        unsafe_allow_html=True,
    )


def render():
    st.markdown("# ❄️ HVAC Analytics")

    if not st.session_state.get("analysis_results"):
        st.info("Load data and run analysis first.")
        return

    res = st.session_state["analysis_results"]
    hv  = res.get("hvac_analytics")

    if hv is None:
        st.warning("HVAC analytics not available.")
        return

    if st.session_state.get("data_source") == "demo":
        st.markdown('<div class="synthetic-banner">ℹ️ SYNTHETIC DATA</div>', unsafe_allow_html=True)

    # KPIs
    c1,c2,c3,c4,c5 = st.columns(5)
    with c1: _kpi("Total HVAC Energy", fmt_number(hv.total_hvac_kwh, suffix=" kWh"))
    with c2: _kpi("HVAC Share", f"{hv.hvac_share_pct:.1f}%")
    with c3: _kpi("Avg Daily HVAC", fmt_number(hv.avg_daily_hvac_kwh, suffix=" kWh"))
    with c4: _kpi("After-Hours Days", str(hv.after_hours_days))
    with c5: _kpi("Temp Correlation", f"{hv.temp_correlation:.2f}")

    st.markdown("---")

    # Efficiency flags
    if hv.efficiency_flags:
        for flag in hv.efficiency_flags:
            st.markdown(f'<div class="alert-warning">⚠️ {flag}</div>', unsafe_allow_html=True)

    # Charts
    col1, col2 = st.columns(2)
    with col1:
        if len(hv.daily_trend) > 0:
            dt = hv.daily_trend[["timestamp","hvac_kwh"]].dropna()
            st.plotly_chart(
                line_chart(dt,"timestamp","hvac_kwh","Daily HVAC Energy Consumption","kWh",
                           color=COLORS["accent"], rolling_avg=True),
                use_container_width=True, config={"displayModeBar": False},
            )
    with col2:
        if len(hv.monthly_summary) > 0:
            st.plotly_chart(
                monthly_bar(hv.monthly_summary,"year_month","total_kwh","Monthly HVAC Energy","kWh"),
                use_container_width=True, config={"displayModeBar": False},
            )

    col3, col4 = st.columns(2)
    with col3:
        if len(hv.hvac_vs_temp) > 0:
            st.plotly_chart(
                scatter_chart(hv.hvac_vs_temp,"outdoor_temp_c","hvac_kwh",
                              "HVAC Energy vs Outdoor Temperature",
                              "Outdoor Temp (°C)","HVAC Energy (kWh)"),
                use_container_width=True, config={"displayModeBar": False},
            )
    with col4:
        if len(hv.hvac_vs_occupancy) > 0:
            st.plotly_chart(
                scatter_chart(hv.hvac_vs_occupancy,"occupancy","hvac_kwh",
                              "HVAC Energy vs Occupancy","Occupancy","HVAC (kWh)"),
                use_container_width=True, config={"displayModeBar": False},
            )

    # Indoor vs Outdoor temperature
    df = st.session_state.get("df")
    if df is not None and "indoor_temp_c" in df.columns and "outdoor_temp_c" in df.columns:
        st.markdown("---")
        st.markdown("### Temperature Trends")
        temp_df = df[["timestamp","indoor_temp_c","outdoor_temp_c"]].dropna()
        import plotly.graph_objects as go
        fig = go.Figure()
        fig.add_trace(go.Scatter(x=temp_df["timestamp"], y=temp_df["outdoor_temp_c"],
                                  mode="lines", name="Outdoor Temp (°C)",
                                  line=dict(color=RED, width=1.5)))
        fig.add_trace(go.Scatter(x=temp_df["timestamp"], y=temp_df["indoor_temp_c"],
                                  mode="lines", name="Indoor Temp (°C)",
                                  line=dict(color=BLUE, width=1.5)))
        fig.update_layout(height=320, template="plotly_white",
                           title="Indoor vs Outdoor Temperature",
                           yaxis_title="Temperature (°C)",
                           paper_bgcolor="white", plot_bgcolor="white",
                           margin=dict(l=50,r=20,t=50,b=40))
        st.plotly_chart(fig, use_container_width=True, config={"displayModeBar": False})

    # After-hours table
    if hv.after_hours_days > 0 and len(hv.after_hours_df) > 0:
        st.markdown("---")
        st.markdown(f"### After-Hours HVAC Operation ({hv.after_hours_days} days detected)")
        st.dataframe(hv.after_hours_df, hide_index=True, use_container_width=True)


render()
