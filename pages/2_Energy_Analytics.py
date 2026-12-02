"""TowerIQ — Energy Analytics Dashboard"""
import sys, os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import streamlit as st
import pandas as pd

st.set_page_config(page_title="TowerIQ — Energy Analytics", page_icon="⚡", layout="wide")

from src.utils.charts import (
    line_chart, bar_chart, monthly_bar, actual_vs_predicted, dual_line_chart
)
from src.utils.helpers import fmt_number, fmt_currency
from src.utils.config import COLORS

NAVY  = COLORS["primary"]
BLUE  = COLORS["secondary"]
AMBER = COLORS["warning"]
GREEN = COLORS["success"]


def _kpi(label, value, sub=""):
    st.markdown(
        f'<div class="kpi-card"><div class="kpi-label">{label}</div>'
        f'<div class="kpi-value">{value}</div>'
        f'<div class="kpi-delta neutral">{sub}</div></div>',
        unsafe_allow_html=True,
    )


def render():
    st.markdown("# ⚡ Energy Analytics")

    if not st.session_state.get("analysis_results"):
        st.info("Load data and run analysis from the sidebar on the Home page.")
        return

    df   = st.session_state["df"]
    res  = st.session_state["analysis_results"]
    cfg  = st.session_state["building_config"]
    ea   = res.get("energy_analytics")
    em   = res.get("energy_model")

    if ea is None:
        st.warning("Energy analytics not available.")
        return

    if st.session_state.get("data_source") == "demo":
        st.markdown(
            '<div class="synthetic-banner">ℹ️ SYNTHETIC DATA — values are computer-generated.</div>',
            unsafe_allow_html=True,
        )

    # -- KPI Row -------------------------------------------------------
    c1,c2,c3,c4,c5 = st.columns(5)
    with c1: _kpi("Total Electricity", fmt_number(ea.total_kwh, suffix=" kWh"))
    with c2: _kpi("Avg Daily", fmt_number(ea.avg_daily_kwh, suffix=" kWh"))
    with c3: _kpi("Peak Demand", fmt_number(ea.peak_demand_kva, suffix=" kVA"))
    with c4: _kpi("HVAC Share", f"{ea.hvac_pct:.1f}%")
    with c5: _kpi("Est. Cost", fmt_currency(ea.estimated_cost))

    st.markdown("---")

    # -- Filters -------------------------------------------------------
    with st.expander("⚙️ Filters", expanded=False):
        col_a, col_b = st.columns(2)
        with col_a:
            weekday_filter = st.multiselect(
                "Day Type", ["Weekday", "Weekend"], default=["Weekday", "Weekend"]
            )
        with col_b:
            if "timestamp" in df.columns:
                ts = pd.to_datetime(df["timestamp"])
                min_d, max_d = ts.min().date(), ts.max().date()
                date_range = st.date_input("Date Range", value=(min_d, max_d))
            else:
                date_range = None

    # Apply filters
    dff = df.copy()
    if "timestamp" in dff.columns:
        dff["timestamp"] = pd.to_datetime(dff["timestamp"])
        if date_range and len(date_range) == 2:
            dff = dff[(dff["timestamp"].dt.date >= date_range[0]) &
                      (dff["timestamp"].dt.date <= date_range[1])]
    if "is_weekend" in dff.columns:
        keep = []
        if "Weekday" in weekday_filter: keep.append(0)
        if "Weekend" in weekday_filter: keep.append(1)
        if keep:
            dff = dff[dff["is_weekend"].isin(keep)]

    # -- Charts --------------------------------------------------------
    col1, col2 = st.columns(2)
    with col1:
        daily = dff[["timestamp","electricity_kwh"]].dropna()
        if len(daily):
            st.plotly_chart(
                line_chart(daily, "timestamp", "electricity_kwh",
                           "Daily Electricity Consumption", "kWh", rolling_avg=True),
                use_container_width=True, config={"displayModeBar": False},
            )

    with col2:
        if len(ea.monthly_summary) > 0:
            st.plotly_chart(
                monthly_bar(ea.monthly_summary, "year_month", "total_kwh",
                            "Monthly Electricity Total", "kWh"),
                use_container_width=True, config={"displayModeBar": False},
            )

    col3, col4 = st.columns(2)
    with col3:
        # Weekday profile
        if len(ea.weekday_profile) > 0:
            day_names = ["Mon","Tue","Wed","Thu","Fri","Sat","Sun"]
            wp = ea.weekday_profile.copy()
            wp["day_name"] = wp["day_of_week"].apply(lambda x: day_names[int(x)] if int(x) < 7 else str(x))
            st.plotly_chart(
                bar_chart(wp, "day_name", "avg_kwh", "Average by Day of Week", "kWh/day"),
                use_container_width=True, config={"displayModeBar": False},
            )

    with col4:
        # Weekday vs weekend comparison
        ww_df = pd.DataFrame({
            "Type": ["Weekday", "Weekend"],
            "Avg kWh": [ea.weekday_avg, ea.weekend_avg],
        })
        st.plotly_chart(
            bar_chart(ww_df, "Type", "Avg kWh",
                      "Weekday vs Weekend Average Consumption", "kWh/day",
                      color=BLUE),
            use_container_width=True, config={"displayModeBar": False},
        )

    # -- ML predictions -----------------------------------------------
    if em and em.trained:
        st.markdown("---")
        st.markdown("### 🤖 ML Prediction Performance")
        c1, c2 = st.columns([2, 1])
        with c1:
            if len(em.y_test) > 0:
                fig = actual_vs_predicted(
                    em.test_timestamps if len(em.test_timestamps) == len(em.y_test) else pd.RangeIndex(len(em.y_test)),
                    em.y_test, em.y_pred,
                    "Actual vs Predicted Electricity Consumption", "kWh",
                )
                st.plotly_chart(fig, use_container_width=True, config={"displayModeBar": False})

        with c2:
            st.markdown(f"**Best Model:** {em.best_model_name}")
            best_m = em.metrics.get(em.best_model_name, {})
            st.metric("MAE",  f"{best_m.get('MAE', '—')} kWh")
            st.metric("RMSE", f"{best_m.get('RMSE', '—')} kWh")
            st.metric("R²",   str(best_m.get("R2", "—")))

            # All model comparison
            m_rows = []
            for mname, mm in em.metrics.items():
                m_rows.append({"Model": mname, "MAE": mm.get("MAE"), "RMSE": mm.get("RMSE"), "R²": mm.get("R2")})
            if m_rows:
                st.dataframe(pd.DataFrame(m_rows), hide_index=True, use_container_width=True)

        # Feature importance
        if em.feature_importance is not None and len(em.feature_importance) > 0:
            st.markdown("**Top Feature Importances**")
            top_fi = em.feature_importance.head(10)
            st.plotly_chart(
                bar_chart(top_fi.iloc[::-1], "importance", "feature",
                          "Feature Importance (Electricity Model)", "Importance"),
                use_container_width=True, config={"displayModeBar": False},
            )

    # -- Forecast -------------------------------------------------------
    if em and em.trained and em.forecast_7d is not None:
        st.markdown("---")
        st.markdown("### 📅 7-Day Electricity Forecast")
        st.markdown(
            '<div class="alert-info">Forecast is based on historical patterns. '
            'Actual consumption depends on future weather, occupancy, and operations.</div>',
            unsafe_allow_html=True,
        )
        st.dataframe(em.forecast_7d, hide_index=True, use_container_width=True)
        from src.utils.helpers import dataframe_to_csv_bytes
        st.download_button(
            "⬇️ Download 7-day Forecast CSV",
            data=dataframe_to_csv_bytes(em.forecast_7d),
            file_name="electricity_forecast_7d.csv",
            mime="text/csv",
        )


# CSS injection (simple re-use)
st.markdown("""
<style>
.kpi-card{background:white;border:1px solid #e2e8f0;border-radius:8px;padding:1rem;text-align:center;margin-bottom:0.5rem}
.kpi-label{font-size:0.75rem;color:#64748b;text-transform:uppercase;font-weight:600}
.kpi-value{font-size:1.6rem;font-weight:700;color:#1e293b}
.kpi-delta.neutral{color:#64748b;font-size:0.8rem}
.synthetic-banner{background:linear-gradient(135deg,#1e3a5f,#2563eb);color:white;padding:0.6rem 1rem;border-radius:6px;font-size:0.85rem;margin-bottom:1rem;font-weight:500}
.alert-info{background:#eff6ff;border:1px solid #3b82f6;border-radius:6px;padding:0.75rem 1rem;color:#1e40af;font-size:0.9rem;margin-bottom:1rem}
</style>
""", unsafe_allow_html=True)

render()
