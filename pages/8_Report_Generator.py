"""TowerIQ — Report Generator Page"""
import sys, os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import streamlit as st
import pandas as pd
from datetime import datetime

st.set_page_config(page_title="TowerIQ — Report Generator", page_icon="📄", layout="wide")

from src.utils.helpers import dataframe_to_csv_bytes, dataframe_to_excel_bytes
from src.utils.config import COLORS

GREEN = COLORS["success"]
NAVY  = COLORS["primary"]

st.markdown("""
<style>
.alert-info{background:#eff6ff;border:1px solid #3b82f6;border-radius:6px;padding:0.75rem 1rem;color:#1e40af;font-size:0.9rem;margin-bottom:1rem}
.alert-warning{background:#fffbeb;border:1px solid #f59e0b;border-radius:6px;padding:0.75rem 1rem;color:#92400e;font-size:0.9rem;margin-bottom:0.5rem}
.alert-success{background:#f0fdf4;border:1px solid #22c55e;border-radius:6px;padding:0.75rem 1rem;color:#14532d;font-size:0.9rem;margin-bottom:0.5rem}
</style>
""", unsafe_allow_html=True)


def render():
    st.markdown("# 📄 Report Generator")

    if not st.session_state.get("analysis_results"):
        st.info("Load data and run analysis first to generate reports.")
        return

    res = st.session_state["analysis_results"]
    cfg = st.session_state["building_config"]
    df  = st.session_state["df"]

    is_synthetic = st.session_state.get("data_source") == "demo"

    if is_synthetic:
        st.markdown(
            '<div class="alert-warning">⚠️ SYNTHETIC DATA — This report is generated from '
            'computer-generated demonstration data. All values are illustrative only.</div>',
            unsafe_allow_html=True,
        )

    st.markdown("### Report Configuration")
    col1, col2 = st.columns(2)
    with col1:
        building_name = st.text_input("Building Name", value=cfg.get("name", "Commercial Tower"))
    with col2:
        if "timestamp" in df.columns:
            ts = pd.to_datetime(df["timestamp"])
            period = f"{ts.min().strftime('%d %b %Y')} – {ts.max().strftime('%d %b %Y')}"
        else:
            period = datetime.now().strftime("%B %Y")
        reporting_period = st.text_input("Reporting Period", value=period)

    # -- PDF Report --------------------------------------------------------
    st.markdown("---")
    st.markdown("### 📋 PDF Efficiency Report")
    st.markdown(
        '<div class="alert-info">The PDF report includes: cover page, executive summary, '
        'efficiency score, energy analysis, water analysis, HVAC analysis, '
        'anomaly findings, recommendations, financial summary, ML model performance, '
        'data quality assessment, and methodology.</div>',
        unsafe_allow_html=True,
    )

    if st.button("🔄 Generate PDF Report", type="primary"):
        with st.spinner("Generating PDF report…"):
            try:
                from src.reporting.pdf_report import generate_pdf_report, REPORTLAB_AVAILABLE
                if not REPORTLAB_AVAILABLE:
                    st.error("ReportLab is not installed. Run: pip install reportlab")
                else:
                    vr = st.session_state.get("validation_report")
                    dqs = vr.data_quality_score if vr else 100.0

                    pdf_bytes = generate_pdf_report(
                        building_name=building_name,
                        reporting_period=reporting_period,
                        efficiency_score=res.get("efficiency_score"),
                        energy_analytics=res.get("energy_analytics"),
                        water_analytics=res.get("water_analytics"),
                        hvac_analytics=res.get("hvac_analytics"),
                        anomaly_result=res.get("anomaly_result"),
                        recommendations=res.get("recommendations", []),
                        cost_summary=res.get("cost_summary"),
                        energy_model=res.get("energy_model"),
                        water_model=res.get("water_model"),
                        data_quality_score=dqs,
                        is_synthetic=is_synthetic,
                    )

                    if pdf_bytes:
                        fname = f"toweriq_report_{building_name.replace(' ','_')}_{datetime.now().strftime('%Y%m%d')}.pdf"
                        st.download_button(
                            "⬇️ Download PDF Report",
                            data=pdf_bytes,
                            file_name=fname,
                            mime="application/pdf",
                        )
                        st.markdown('<div class="alert-success">✅ PDF report generated successfully.</div>',
                                    unsafe_allow_html=True)

                        # Log to database
                        try:
                            from src.database.db import save_report_record
                            ea = res.get("energy_analytics")
                            eff = res.get("efficiency_score")
                            save_report_record(
                                dataset_id=1,
                                report_type="pdf",
                                summary={
                                    "building": building_name,
                                    "period": reporting_period,
                                    "efficiency_score": eff.overall if eff else None,
                                    "total_kwh": ea.total_kwh if ea else None,
                                },
                            )
                        except Exception:
                            pass
                    else:
                        st.error("PDF generation returned empty content. Check ReportLab installation.")

            except Exception as exc:
                st.error(f"PDF generation failed: {exc}")

    # -- Data Exports -------------------------------------------------------
    st.markdown("---")
    st.markdown("### 📊 Data Exports")

    ea   = res.get("energy_analytics")
    wa   = res.get("water_analytics")
    hv   = res.get("hvac_analytics")
    anom = res.get("anomaly_result")
    recs = res.get("recommendations", [])
    eff  = res.get("efficiency_score")

    col_e1, col_e2, col_e3 = st.columns(3)

    with col_e1:
        st.markdown("**Raw Dataset**")
        st.download_button(
            "⬇️ Full Dataset CSV",
            data=dataframe_to_csv_bytes(df),
            file_name="toweriq_full_dataset.csv",
            mime="text/csv",
            use_container_width=True,
        )

    with col_e2:
        if anom and anom.trained and len(anom.anomaly_records) > 0:
            st.markdown("**Anomaly Report**")
            an_df = anom.anomaly_records[[c for c in [
                "timestamp","anomaly_severity","anomaly_system",
                "electricity_kwh","anomaly_expected","anomaly_deviation_pct",
                "anomaly_explanation",
            ] if c in anom.anomaly_records.columns]]
            st.download_button(
                "⬇️ Anomaly Report CSV",
                data=dataframe_to_csv_bytes(an_df),
                file_name="toweriq_anomalies.csv",
                mime="text/csv",
                use_container_width=True,
            )

    with col_e3:
        if recs:
            st.markdown("**Recommendations**")
            rec_df = pd.DataFrame([{
                "ID": r.id, "Title": r.title, "Category": r.category,
                "Priority": r.priority, "Annual Saving (₹)": r.annual_saving,
                "Horizon": r.horizon,
            } for r in recs])
            st.download_button(
                "⬇️ Recommendations CSV",
                data=dataframe_to_csv_bytes(rec_df),
                file_name="toweriq_recommendations.csv",
                mime="text/csv",
                use_container_width=True,
            )

    # Comprehensive Excel export
    st.markdown("---")
    st.markdown("**Comprehensive Analytics Excel Workbook**")
    if st.button("📊 Generate Excel Export"):
        sheets = {"Building Data": df}
        if ea and len(ea.monthly_summary) > 0:
            sheets["Monthly Energy"] = ea.monthly_summary
        if wa and len(wa.monthly_summary) > 0:
            sheets["Monthly Water"] = wa.monthly_summary
        if anom and anom.trained and len(anom.anomaly_records) > 0:
            sheets["Anomalies"] = anom.anomaly_records.head(200)
        if recs:
            sheets["Recommendations"] = pd.DataFrame([{
                "ID": r.id,"Title": r.title,"Category": r.category,
                "Priority": r.priority,"Annual Saving": r.annual_saving,
                "Monthly Saving": r.monthly_saving,"Confidence": r.confidence,
            } for r in recs])
        if eff:
            sheets["Efficiency Scores"] = pd.DataFrame([{
                "Overall": eff.overall, "Energy": eff.energy_score,
                "Water": eff.water_score, "HVAC": eff.hvac_score,
                "Operational": eff.operational_score, "Label": eff.label,
            }])

        xlsx = dataframe_to_excel_bytes(sheets)
        fname = f"toweriq_analytics_{datetime.now().strftime('%Y%m%d')}.xlsx"
        st.download_button(
            "⬇️ Download Complete Excel Workbook",
            data=xlsx, file_name=fname,
            mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        )


render()
