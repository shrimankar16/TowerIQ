"""
TowerIQ — Executive Overview (page module, also embedded in app.py)
"""

import sys, os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import streamlit as st
import pandas as pd
import plotly.graph_objects as go

from src.utils.charts import (
    line_chart, gauge_chart, pie_chart, bar_chart, monthly_bar
)
from src.utils.helpers import fmt_number, fmt_currency, fmt_pct, pct_change_safe, score_label, score_color
from src.utils.config import COLORS

NAVY = COLORS["primary"]
BLUE = COLORS["secondary"]
GREEN = COLORS["success"]
AMBER = COLORS["warning"]
RED   = COLORS["danger"]


def _kpi(label, value, delta=None, delta_inverted=False):
    """Render a compact KPI card."""
    if delta is not None:
        if delta_inverted:
            cls = "positive" if delta < 0 else "negative"
        else:
            cls = "positive" if delta > 0 else ("negative" if delta < 0 else "neutral")
        sign = "▲ " if delta > 0 else ("▼ " if delta < 0 else "")
        delta_html = f'<div class="kpi-delta {cls}">{sign}{abs(delta):.1f}%</div>'
    else:
        delta_html = ""
    st.markdown(
        f'<div class="kpi-card">'
        f'<div class="kpi-label">{label}</div>'
        f'<div class="kpi-value">{value}</div>'
        f'{delta_html}'
        f'</div>',
        unsafe_allow_html=True,
    )


def render(df: pd.DataFrame, results: dict, cfg: dict):
    """Render the executive overview. Called from app.py and from the page file."""
    ea   = results.get("energy_analytics")
    wa   = results.get("water_analytics")
    hv   = results.get("hvac_analytics")
    eff  = results.get("efficiency_score")
    anom = results.get("anomaly_result")
    recs = results.get("recommendations", [])
    cost = results.get("cost_summary")

    st.markdown('<h2 class="section-header">Executive Overview</h2>', unsafe_allow_html=True)

    # -- Row 1: Score + KPIs -----------------------------------------------
    col_score, col_kpis = st.columns([1, 3])

    with col_score:
        if eff:
            sc = eff.overall
            lbl = score_label(sc)
            clr = score_color(sc)
            fig_gauge = gauge_chart(sc, "Efficiency Index", color=clr, height=240)
            st.plotly_chart(fig_gauge, use_container_width=True, config={"displayModeBar": False})
            st.markdown(
                f'<div style="text-align:center;margin-top:-1rem">'
                f'<span class="score-badge" style="background:{clr};color:white">{lbl}</span></div>',
                unsafe_allow_html=True,
            )
        else:
            st.info("Run analysis to see score.")

    with col_kpis:
        c1, c2, c3, c4 = st.columns(4)
        with c1:
            if ea:
                _kpi("Total Electricity", fmt_number(ea.total_kwh, suffix=" kWh"))
                _kpi("Avg Daily", fmt_number(ea.avg_daily_kwh, suffix=" kWh"))
            else:
                _kpi("Total Electricity", "—")
        with c2:
            if wa:
                _kpi("Total Water", fmt_number(wa.total_kl, suffix=" KL"))
                _kpi("Per Occupant", f"{wa.per_occupant_avg*1000:.1f} L/day")
            else:
                _kpi("Total Water", "—")
        with c3:
            if cost:
                _kpi("Total Resource Cost", fmt_currency(cost.total_resource_cost))
                _kpi("Monthly Cost", fmt_currency(cost.avg_monthly_total_cost))
            else:
                _kpi("Est. Cost", "—")
        with c4:
            if anom and anom.trained:
                _kpi("Anomalies", str(anom.total_anomalies),
                     delta=None)
                _kpi("Critical", str(anom.critical_count))
            else:
                _kpi("Anomalies", "—")

    st.markdown("---")

    # -- Row 2: Trend charts -----------------------------------------------
    if ea and wa:
        c1, c2 = st.columns(2)
        with c1:
            if len(ea.daily_trend) > 0:
                fig = line_chart(
                    ea.daily_trend, "timestamp", "electricity_kwh",
                    title="Electricity Consumption Trend (kWh/day)",
                    y_label="kWh", rolling_avg=True,
                )
                st.plotly_chart(fig, use_container_width=True, config={"displayModeBar": False})
        with c2:
            if len(wa.daily_trend) > 0:
                fig = line_chart(
                    wa.daily_trend, "timestamp", "water_kl",
                    title="Water Consumption Trend (KL/day)",
                    y_label="KL", color=COLORS["accent"], rolling_avg=True,
                )
                st.plotly_chart(fig, use_container_width=True, config={"displayModeBar": False})

    # -- Row 3: Sub-scores + Resource breakdown ----------------------------
    if eff:
        c1, c2 = st.columns(2)
        with c1:
            st.markdown("**Efficiency Sub-Scores**")
            sub = {
                "Energy":      eff.energy_score,
                "Water":       eff.water_score,
                "HVAC":        eff.hvac_score,
                "Operational": eff.operational_score,
            }
            sub_df = pd.DataFrame(list(sub.items()), columns=["Category", "Score"])
            colors_list = [score_color(v) for v in sub_df["Score"]]
            fig_sub = go.Figure(go.Bar(
                x=sub_df["Category"], y=sub_df["Score"],
                marker_color=colors_list,
                text=sub_df["Score"].round(1).astype(str),
                textposition="outside",
            ))
            fig_sub.update_layout(
                height=280, margin=dict(l=30, r=20, t=20, b=30),
                yaxis_range=[0, 110], paper_bgcolor="white",
                plot_bgcolor="white", font=dict(family="Helvetica"),
                yaxis=dict(gridcolor="#f1f5f9"),
            )
            st.plotly_chart(fig_sub, use_container_width=True, config={"displayModeBar": False})

        with c2:
            if cost and cost.cost_breakdown:
                st.markdown("**Resource Cost Breakdown**")
                labels = list(cost.cost_breakdown.keys())
                vals   = list(cost.cost_breakdown.values())
                fig_pie = pie_chart(labels, vals, height=280)
                st.plotly_chart(fig_pie, use_container_width=True, config={"displayModeBar": False})

    # -- Row 4: Dynamic insights -------------------------------------------
    st.markdown("---")
    st.markdown("### 💡 Key Findings")

    insights = _generate_insights(df, ea, wa, hv, eff, anom, recs, cost)
    if insights:
        cols = st.columns(2)
        for i, insight in enumerate(insights):
            with cols[i % 2]:
                icon = insight.get("icon", "ℹ️")
                level = insight.get("level", "info")
                css_cls = {
                    "warning": "alert-warning",
                    "danger":  "alert-danger",
                    "success": "alert-success",
                    "info":    "alert-info",
                }.get(level, "alert-info")
                st.markdown(
                    f'<div class="{css_cls}">{icon} {insight["text"]}</div>',
                    unsafe_allow_html=True,
                )
                st.markdown("")
    else:
        st.info("Run analysis to generate insights.")

    # -- Row 5: Top recommendations ----------------------------------------
    if recs:
        st.markdown("---")
        st.markdown("### 🎯 Top Optimization Opportunities")
        for rec in recs[:4]:
            priority_color = {"High": RED, "Medium": AMBER, "Low": GREEN}.get(rec.priority, BLUE)
            st.markdown(
                f'<div style="background:white;border:1px solid #e2e8f0;border-left:4px solid {priority_color};'
                f'border-radius:6px;padding:0.8rem 1rem;margin-bottom:0.5rem">'
                f'<b>{rec.title}</b> '
                f'<span style="background:{priority_color};color:white;padding:2px 8px;border-radius:50px;font-size:0.75rem;margin-left:0.5rem">{rec.priority}</span>'
                f'<div style="color:#64748b;font-size:0.85rem;margin-top:0.3rem">'
                f'{rec.category} · {rec.horizon} · Est. ₹{rec.annual_saving:,.0f}/year'
                f'</div></div>',
                unsafe_allow_html=True,
            )


def _generate_insights(df, ea, wa, hv, eff, anom, recs, cost):
    insights = []

    if ea:
        # Period comparison
        pc = ea.period_comparison
        if pc:
            change = pc["change_pct"]
            direction = "higher" if change > 0 else "lower"
            level = "warning" if change > 10 else ("success" if change < -5 else "info")
            icon = "⚡"
            insights.append({
                "text": f"Electricity usage is {abs(change):.1f}% {direction} than the previous 30-day period.",
                "level": level, "icon": icon,
            })

        # HVAC share
        if ea.hvac_pct > 50:
            insights.append({
                "text": f"HVAC accounts for {ea.hvac_pct:.1f}% of electricity — above the 50% benchmark.",
                "level": "warning", "icon": "❄️",
            })

        # Weekend vs weekday
        if ea.weekday_weekend_ratio < 1.5:
            insights.append({
                "text": f"Weekend electricity is {ea.weekday_avg/max(ea.weekend_avg,1):.1f}× weekday — relatively high weekend baseline.",
                "level": "warning", "icon": "📅",
            })

    if wa:
        pc = wa.period_comparison
        if pc and pc["change_pct"] > 15:
            insights.append({
                "text": f"Water usage increased {pc['change_pct']:.1f}% vs previous period — investigate causes.",
                "level": "warning", "icon": "💧",
            })
        if wa.potential_leak_days > 3:
            insights.append({
                "text": f"Potential water anomaly on {wa.potential_leak_days} days. Physical inspection recommended.",
                "level": "danger", "icon": "🚿",
            })

    if anom and anom.trained:
        if anom.critical_count > 0:
            insights.append({
                "text": f"{anom.critical_count} critical anomalies require immediate investigation.",
                "level": "danger", "icon": "🚨",
            })
        elif anom.high_count > 2:
            insights.append({
                "text": f"{anom.high_count} high-severity anomalies detected this period.",
                "level": "warning", "icon": "⚠️",
            })

    if eff:
        if eff.overall >= 75:
            insights.append({
                "text": f"Building efficiency is rated '{eff.label}' ({eff.overall:.1f}/100) — above the 75-point threshold.",
                "level": "success", "icon": "✅",
            })
        elif eff.overall < 60:
            insights.append({
                "text": f"Efficiency score is {eff.overall:.1f}/100 — significant improvement potential exists.",
                "level": "warning", "icon": "📉",
            })

    if recs:
        total_saving = sum(r.annual_saving for r in recs)
        if total_saving > 0:
            insights.append({
                "text": f"Total estimated savings opportunity: ₹{total_saving:,.0f}/year across {len(recs)} recommendations.",
                "level": "info", "icon": "💰",
            })

    return insights[:8]


# ---------------------------------------------------------------------------
# Standalone Streamlit page
# ---------------------------------------------------------------------------
if __name__ != "__main__":
    # When loaded as a Streamlit page directly
    if "data_loaded" in st.session_state and st.session_state.get("analysis_results"):
        render(
            st.session_state["df"],
            st.session_state["analysis_results"],
            st.session_state["building_config"],
        )
    else:
        st.info("Please load data and run analysis from the main page (app.py).")
