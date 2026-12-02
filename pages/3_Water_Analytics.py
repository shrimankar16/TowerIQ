"""TowerIQ — Water Analytics Dashboard"""
import sys, os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import streamlit as st
import pandas as pd

st.set_page_config(page_title="TowerIQ — Water Analytics", page_icon="💧", layout="wide")

from src.utils.charts import line_chart, bar_chart, monthly_bar, actual_vs_predicted
from src.utils.helpers import fmt_number, fmt_currency
from src.utils.config import COLORS

ACCENT = COLORS["accent"]
BLUE   = COLORS["secondary"]


def _kpi(label, value):
    st.markdown(
        f'<div class="kpi-card"><div class="kpi-label">{label}</div>'
        f'<div class="kpi-value">{value}</div></div>',
        unsafe_allow_html=True,
    )

st.markdown("""
<style>
.kpi-card{background:white;border:1px solid #e2e8f0;border-radius:8px;padding:1rem;text-align:center;margin-bottom:0.5rem}
.kpi-label{font-size:0.75rem;color:#64748b;text-transform:uppercase;font-weight:600}
.kpi-value{font-size:1.6rem;font-weight:700;color:#1e293b}
.synthetic-banner{background:linear-gradient(135deg,#1e3a5f,#2563eb);color:white;padding:0.6rem 1rem;border-radius:6px;font-size:0.85rem;margin-bottom:1rem}
.alert-warning{background:#fffbeb;border:1px solid #f59e0b;border-radius:6px;padding:0.75rem 1rem;color:#92400e;font-size:0.9rem;margin-bottom:0.5rem}
.alert-info{background:#eff6ff;border:1px solid #3b82f6;border-radius:6px;padding:0.75rem 1rem;color:#1e40af;font-size:0.9rem;margin-bottom:0.5rem}
</style>
""", unsafe_allow_html=True)


def render():
    st.markdown("# 💧 Water Analytics")

    if not st.session_state.get("analysis_results"):
        st.info("Load data and run analysis first.")
        return

    df  = st.session_state["df"]
    res = st.session_state["analysis_results"]
    wa  = res.get("water_analytics")
    wm  = res.get("water_model")

    if wa is None:
        st.warning("Water analytics not available — ensure water_kl column exists.")
        return

    if st.session_state.get("data_source") == "demo":
        st.markdown('<div class="synthetic-banner">ℹ️ SYNTHETIC DATA</div>', unsafe_allow_html=True)

    # KPIs
    c1,c2,c3,c4,c5 = st.columns(5)
    with c1: _kpi("Total Water", fmt_number(wa.total_kl, suffix=" KL"))
    with c2: _kpi("Daily Average", fmt_number(wa.avg_daily_kl, suffix=" KL"))
    with c3: _kpi("Per Occupant", f"{wa.per_occupant_avg*1000:.1f} L/day")
    with c4: _kpi("Potential Leak Days", str(wa.potential_leak_days))
    with c5: _kpi("Est. Cost", fmt_currency(wa.estimated_cost))

    st.markdown("---")

    # Alerts
    if wa.potential_leak_days > 3:
        st.markdown(
            f'<div class="alert-warning">⚠️ {wa.potential_leak_days} days of elevated water usage '
            'during low-occupancy detected. This may indicate a leak or unscheduled water operation. '
            '<b>Physical inspection recommended.</b> ML detection alone does not confirm a leak.</div>',
            unsafe_allow_html=True,
        )

    # Charts
    col1, col2 = st.columns(2)
    with col1:
        daily = wa.daily_trend[["timestamp","water_kl"]].dropna()
        if len(daily):
            st.plotly_chart(
                line_chart(daily,"timestamp","water_kl","Daily Water Consumption","KL",
                           color=ACCENT, rolling_avg=True),
                use_container_width=True, config={"displayModeBar": False},
            )
    with col2:
        if len(wa.monthly_summary) > 0:
            st.plotly_chart(
                monthly_bar(wa.monthly_summary,"year_month","total_kl",
                            "Monthly Water Consumption","KL"),
                use_container_width=True, config={"displayModeBar": False},
            )

    col3, col4 = st.columns(2)
    with col3:
        if len(wa.weekday_profile) > 0:
            day_names = ["Mon","Tue","Wed","Thu","Fri","Sat","Sun"]
            wp = wa.weekday_profile.copy()
            wp["day_name"] = wp["day_of_week"].apply(lambda x: day_names[int(x)] if int(x)<7 else str(x))
            st.plotly_chart(
                bar_chart(wp,"day_name","avg_kl","Average Water by Day of Week","KL/day",color=ACCENT),
                use_container_width=True, config={"displayModeBar": False},
            )
    with col4:
        ww_df = pd.DataFrame({"Type":["Weekday","Weekend"],"Avg KL":[wa.weekday_avg, wa.weekend_avg]})
        st.plotly_chart(
            bar_chart(ww_df,"Type","Avg KL","Weekday vs Weekend Water Usage","KL/day",color=ACCENT),
            use_container_width=True, config={"displayModeBar": False},
        )

    # ML model
    if wm and wm.trained:
        st.markdown("---")
        st.markdown("### 🤖 Water Prediction Model")
        c1, c2 = st.columns([2,1])
        with c1:
            if len(wm.y_test) > 0:
                st.plotly_chart(
                    actual_vs_predicted(
                        wm.test_timestamps if len(wm.test_timestamps)==len(wm.y_test) else pd.RangeIndex(len(wm.y_test)),
                        wm.y_test, wm.y_pred, "Actual vs Predicted Water Consumption", "KL"
                    ),
                    use_container_width=True, config={"displayModeBar": False},
                )
        with c2:
            st.markdown(f"**Best Model:** {wm.best_model_name}")
            best_m = wm.metrics.get(wm.best_model_name,{})
            st.metric("MAE", f"{best_m.get('MAE','—')} KL")
            st.metric("RMSE",f"{best_m.get('RMSE','—')} KL")
            st.metric("R²",  str(best_m.get("R2","—")))

    # Period comparison
    if wa.period_comparison:
        pc = wa.period_comparison
        st.markdown("---")
        st.markdown("### Period Comparison (Last 30 days vs Prior 30 days)")
        col_a, col_b, col_c = st.columns(3)
        col_a.metric("Current Period", f"{pc['current_period']:,.0f} KL")
        col_b.metric("Previous Period", f"{pc['previous_period']:,.0f} KL")
        col_c.metric("Change", f"{pc['change_pct']:+.1f}%",
                     delta=f"{pc['change_pct']:.1f}%",
                     delta_color="inverse")


render()
