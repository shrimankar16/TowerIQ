"""TowerIQ — Optimization Recommendations Dashboard"""
import sys, os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import streamlit as st
import pandas as pd
import plotly.graph_objects as go

st.set_page_config(page_title="TowerIQ — Recommendations", page_icon="🎯", layout="wide")

from src.utils.config import COLORS
from src.utils.helpers import dataframe_to_csv_bytes, dataframe_to_excel_bytes

RED   = COLORS["danger"]
AMBER = COLORS["warning"]
GREEN = COLORS["success"]
BLUE  = COLORS["secondary"]
NAVY  = COLORS["primary"]

st.markdown("""
<style>
.rec-card{background:white;border:1px solid #e2e8f0;border-left:4px solid #2563eb;border-radius:8px;padding:1rem 1.2rem;margin-bottom:0.8rem}
.rec-title{font-size:1rem;font-weight:700;color:#1e3a5f;margin-bottom:0.3rem}
.rec-meta{font-size:0.8rem;color:#64748b;margin-bottom:0.5rem}
.rec-body{font-size:0.9rem;color:#334155;line-height:1.5}
.rec-saving{font-size:0.85rem;font-weight:600;color:#16a34a;margin-top:0.4rem}
.badge{display:inline-block;padding:2px 10px;border-radius:50px;font-size:0.75rem;font-weight:600;margin-right:4px}
.badge-high{background:#fef2f2;color:#991b1b}
.badge-medium{background:#fffbeb;color:#92400e}
.badge-low{background:#f0fdf4;color:#14532d}
.kpi-card{background:white;border:1px solid #e2e8f0;border-radius:8px;padding:1rem;text-align:center;margin-bottom:0.5rem}
.kpi-label{font-size:0.75rem;color:#64748b;text-transform:uppercase;font-weight:600}
.kpi-value{font-size:1.6rem;font-weight:700;color:#1e293b}
.alert-info{background:#eff6ff;border:1px solid #3b82f6;border-radius:6px;padding:0.75rem 1rem;color:#1e40af;font-size:0.9rem;margin-bottom:1rem}
.synthetic-banner{background:linear-gradient(135deg,#1e3a5f,#2563eb);color:white;padding:0.6rem 1rem;border-radius:6px;font-size:0.85rem;margin-bottom:1rem}
</style>
""", unsafe_allow_html=True)


def render():
    st.markdown("# 🎯 Optimization Recommendations")

    if not st.session_state.get("analysis_results"):
        st.info("Load data and run analysis first.")
        return

    res  = st.session_state["analysis_results"]
    recs = res.get("recommendations", [])

    if not recs:
        st.warning("No recommendations generated. Run analysis with more data.")
        return

    if st.session_state.get("data_source") == "demo":
        st.markdown('<div class="synthetic-banner">ℹ️ SYNTHETIC DATA</div>', unsafe_allow_html=True)

    st.markdown(
        '<div class="alert-info">💡 Recommendations are generated from ML findings, '
        'statistical analysis, and rule-based logic. Financial estimates use stated assumptions '
        'and are <b>estimated potential savings</b>, not guaranteed outcomes.</div>',
        unsafe_allow_html=True,
    )

    # Summary KPIs
    total_saving = sum(r.annual_saving for r in recs)
    high_count   = sum(1 for r in recs if r.priority == "High")
    categories   = list(set(r.category for r in recs))

    c1,c2,c3,c4 = st.columns(4)
    with c1:
        st.markdown(
            f'<div class="kpi-card"><div class="kpi-label">Total Recommendations</div>'
            f'<div class="kpi-value">{len(recs)}</div></div>',
            unsafe_allow_html=True,
        )
    with c2:
        st.markdown(
            f'<div class="kpi-card"><div class="kpi-label">High Priority</div>'
            f'<div class="kpi-value" style="color:{RED}">{high_count}</div></div>',
            unsafe_allow_html=True,
        )
    with c3:
        st.markdown(
            f'<div class="kpi-card"><div class="kpi-label">Est. Annual Savings</div>'
            f'<div class="kpi-value" style="color:{GREEN}">₹{total_saving:,.0f}</div></div>',
            unsafe_allow_html=True,
        )
    with c4:
        st.markdown(
            f'<div class="kpi-card"><div class="kpi-label">Categories</div>'
            f'<div class="kpi-value">{len(categories)}</div></div>',
            unsafe_allow_html=True,
        )

    st.markdown("---")

    # Filters
    col_f1, col_f2, col_f3 = st.columns(3)
    with col_f1:
        cat_filter = st.multiselect("Category",
            ["Energy","HVAC","Water","Operational"], default=["Energy","HVAC","Water","Operational"])
    with col_f2:
        pri_filter = st.multiselect("Priority", ["High","Medium","Low"], default=["High","Medium","Low"])
    with col_f3:
        horizon_opts = list(set(r.horizon for r in recs))
        hor_filter = st.multiselect("Time Horizon", horizon_opts, default=horizon_opts)

    filtered = [r for r in recs
                if r.category in cat_filter
                and r.priority in pri_filter
                and r.horizon in hor_filter]

    # Savings by category chart
    col_chart1, col_chart2 = st.columns(2)
    with col_chart1:
        cat_savings = {}
        for r in filtered:
            cat_savings[r.category] = cat_savings.get(r.category, 0) + r.annual_saving
        if cat_savings:
            cs_df = pd.DataFrame(list(cat_savings.items()), columns=["Category","Savings"])
            fig = go.Figure(go.Bar(
                x=cs_df["Category"], y=cs_df["Savings"],
                marker_color=[RED, AMBER, BLUE, GREEN][:len(cs_df)],
                text=[f"₹{v:,.0f}" for v in cs_df["Savings"]],
                textposition="outside",
            ))
            fig.update_layout(title="Est. Annual Savings by Category",height=300,
                               template="plotly_white",yaxis_title="₹/year",
                               paper_bgcolor="white",plot_bgcolor="white",
                               margin=dict(l=40,r=20,t=50,b=40))
            st.plotly_chart(fig, use_container_width=True, config={"displayModeBar": False})

    with col_chart2:
        pri_counts = {}
        for r in filtered:
            pri_counts[r.priority] = pri_counts.get(r.priority, 0) + 1
        if pri_counts:
            pc_df = pd.DataFrame(list(pri_counts.items()), columns=["Priority","Count"])
            colors_list = [{"High":RED,"Medium":AMBER,"Low":GREEN}.get(p,BLUE) for p in pc_df["Priority"]]
            fig2 = go.Figure(go.Bar(
                x=pc_df["Priority"], y=pc_df["Count"],
                marker_color=colors_list,
                text=pc_df["Count"], textposition="outside",
            ))
            fig2.update_layout(title="Recommendations by Priority", height=300,
                                template="plotly_white", paper_bgcolor="white",
                                plot_bgcolor="white", margin=dict(l=40,r=20,t=50,b=40))
            st.plotly_chart(fig2, use_container_width=True, config={"displayModeBar": False})

    st.markdown("---")
    st.markdown(f"### Recommendations ({len(filtered)} shown)")

    for rec in filtered:
        priority_color = {"High": RED, "Medium": AMBER, "Low": GREEN}.get(rec.priority, BLUE)
        badge_cls = f"badge-{rec.priority.lower()}"

        with st.expander(f"[{rec.id}] {rec.title}", expanded=rec.priority == "High"):
            col_meta, col_savings = st.columns([3, 1])
            with col_meta:
                st.markdown(
                    f'<span class="badge {badge_cls}">{rec.priority}</span>'
                    f'<span class="badge" style="background:#eff6ff;color:#1e40af">{rec.category}</span>'
                    f'<span class="badge" style="background:#f8fafc;color:#334155">{rec.horizon}</span>'
                    f'<span class="badge" style="background:#f0fdf4;color:#166534">{rec.implementation_difficulty}</span>',
                    unsafe_allow_html=True,
                )
                st.markdown(f"**Problem Identified:**  \n{rec.problem_identified}")
                st.markdown(f"**Supporting Evidence:**  \n{rec.supporting_evidence}")
                st.markdown(f"**Recommendation:**  \n{rec.recommendation}")
                st.markdown(f"**Expected Impact:**  \n{rec.expected_impact}")

            with col_savings:
                st.metric("Est. Annual Saving", f"₹{rec.annual_saving:,.0f}")
                st.metric("Monthly Saving",     f"₹{rec.monthly_saving:,.0f}")
                st.markdown(f"**Confidence:** {rec.confidence}")
                st.markdown(f"**Difficulty:** {rec.implementation_difficulty}")

            with st.expander("💰 Savings Calculation Details"):
                st.markdown(f"**Formula:**  \n`{rec.savings_formula}`")
                st.markdown(f"**Assumptions:**  \n{rec.savings_assumptions}")

    # Export
    st.markdown("---")
    if filtered:
        rec_data = [{
            "ID":              r.id,
            "Title":           r.title,
            "Category":        r.category,
            "Priority":        r.priority,
            "Time Horizon":    r.horizon,
            "Difficulty":      r.implementation_difficulty,
            "Problem":         r.problem_identified,
            "Evidence":        r.supporting_evidence,
            "Recommendation":  r.recommendation,
            "Est. Annual Saving (INR)": r.annual_saving,
            "Est. Monthly Saving (INR)": r.monthly_saving,
            "Confidence":      r.confidence,
            "Savings Formula": r.savings_formula,
        } for r in filtered]
        rec_df = pd.DataFrame(rec_data)

        col_e1, col_e2 = st.columns(2)
        with col_e1:
            st.download_button(
                "⬇️ Download Recommendations CSV",
                data=dataframe_to_csv_bytes(rec_df),
                file_name="recommendations.csv", mime="text/csv",
            )
        with col_e2:
            st.download_button(
                "⬇️ Download Recommendations Excel",
                data=dataframe_to_excel_bytes({"Recommendations": rec_df}),
                file_name="recommendations.xlsx",
                mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
            )


render()
