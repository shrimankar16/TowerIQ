"""
TowerIQ — PDF Report Generator
Generates a professional multi-page PDF efficiency report using ReportLab.
"""

import io
import logging
import os
from datetime import datetime
from typing import Any, Dict, List, Optional

import pandas as pd

logger = logging.getLogger(__name__)


# ---------------------------------------------------------------------------
# ReportLab imports with graceful fallback
# ---------------------------------------------------------------------------
try:
    from reportlab.lib import colors
    from reportlab.lib.enums import TA_CENTER, TA_LEFT, TA_RIGHT
    from reportlab.lib.pagesizes import A4
    from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
    from reportlab.lib.units import cm, mm
    from reportlab.platypus import (
        HRFlowable, Image, PageBreak, Paragraph, SimpleDocTemplate,
        Spacer, Table, TableStyle,
    )
    REPORTLAB_AVAILABLE = True
except ImportError:
    REPORTLAB_AVAILABLE = False
    logger.warning("ReportLab not installed — PDF generation will be unavailable.")


# ---------------------------------------------------------------------------
# Constants
# ---------------------------------------------------------------------------

NAVY   = colors.Color(30/255, 58/255, 95/255)   if REPORTLAB_AVAILABLE else None
BLUE   = colors.Color(37/255, 99/255, 235/255)  if REPORTLAB_AVAILABLE else None
GREEN  = colors.Color(22/255, 163/255, 74/255)  if REPORTLAB_AVAILABLE else None
AMBER  = colors.Color(217/255, 119/255, 6/255)  if REPORTLAB_AVAILABLE else None
RED    = colors.Color(220/255, 38/255, 38/255)  if REPORTLAB_AVAILABLE else None
GREY   = colors.Color(100/255, 116/255, 139/255)if REPORTLAB_AVAILABLE else None
LIGHT  = colors.Color(248/255, 250/255, 252/255)if REPORTLAB_AVAILABLE else None

DISCLAIMER = (
    "⚠ DISCLAIMER: This report contains synthetic demonstration data generated for "
    "evaluation purposes only. All consumption figures, scores, and financial estimates "
    "presented here are model outputs and must not be used for financial, engineering, "
    "or compliance decisions without verification against actual metered data. "
    "Efficiency scores are relative assessments based on the available dataset and are "
    "not official industry certifications."
)


# ---------------------------------------------------------------------------
# Public entry point
# ---------------------------------------------------------------------------

def generate_pdf_report(
    building_name: str,
    reporting_period: str,
    efficiency_score: Any,
    energy_analytics: Any,
    water_analytics: Any,
    hvac_analytics: Any,
    anomaly_result: Any,
    recommendations: List[Any],
    cost_summary: Any,
    energy_model: Any,
    water_model: Any,
    data_quality_score: float,
    is_synthetic: bool = True,
) -> bytes:
    """
    Generate a PDF report and return the bytes.

    Returns empty bytes if ReportLab is unavailable.
    """
    if not REPORTLAB_AVAILABLE:
        logger.error("ReportLab not available — cannot generate PDF.")
        return b""

    buf = io.BytesIO()
    doc = SimpleDocTemplate(
        buf, pagesize=A4,
        leftMargin=2*cm, rightMargin=2*cm,
        topMargin=2*cm, bottomMargin=2*cm,
        title=f"TowerIQ Efficiency Report — {building_name}",
        author="TowerIQ Platform",
    )

    styles = _build_styles()
    story = []

    # Pages
    _add_cover(story, styles, building_name, reporting_period, is_synthetic)
    story.append(PageBreak())
    _add_executive_summary(story, styles, efficiency_score, energy_analytics,
                            water_analytics, anomaly_result, cost_summary)
    story.append(PageBreak())
    _add_efficiency_score_section(story, styles, efficiency_score)
    story.append(PageBreak())
    _add_energy_section(story, styles, energy_analytics)
    story.append(PageBreak())
    _add_water_section(story, styles, water_analytics)
    story.append(PageBreak())
    _add_hvac_section(story, styles, hvac_analytics)
    story.append(PageBreak())
    _add_anomaly_section(story, styles, anomaly_result)
    story.append(PageBreak())
    _add_recommendations_section(story, styles, recommendations)
    story.append(PageBreak())
    _add_financial_section(story, styles, cost_summary, recommendations)
    story.append(PageBreak())
    _add_model_performance(story, styles, energy_model, water_model)
    story.append(PageBreak())
    _add_data_quality_section(story, styles, data_quality_score)
    story.append(PageBreak())
    _add_methodology(story, styles)

    doc.build(story, onFirstPage=_add_page_number, onLaterPages=_add_page_number)
    return buf.getvalue()


# ---------------------------------------------------------------------------
# Section builders
# ---------------------------------------------------------------------------

def _add_cover(story, styles, building_name, period, is_synthetic):
    story.append(Spacer(1, 2*cm))
    story.append(Paragraph("TOWERIQ", styles["title_main"]))
    story.append(Paragraph("Commercial Tower Efficiency Intelligence Platform", styles["subtitle"]))
    story.append(Spacer(1, 1*cm))
    story.append(HRFlowable(width="100%", thickness=2, color=NAVY))
    story.append(Spacer(1, 0.5*cm))
    story.append(Paragraph("BUILDING EFFICIENCY ASSESSMENT REPORT", styles["section_title"]))
    story.append(Spacer(1, 1.5*cm))

    cover_data = [
        ["Building", building_name],
        ["Reporting Period", period],
        ["Report Generated", datetime.now().strftime("%d %B %Y, %H:%M")],
        ["Report Type", "Synthetic Demonstration" if is_synthetic else "Operational Assessment"],
        ["Platform", "TowerIQ v1.0.0 — Yantrayuv Assignment"],
    ]
    tbl = Table(cover_data, colWidths=[5*cm, 12*cm])
    tbl.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (0, -1), LIGHT),
        ("FONTNAME", (0, 0), (0, -1), "Helvetica-Bold"),
        ("FONTNAME", (1, 0), (1, -1), "Helvetica"),
        ("FONTSIZE", (0, 0), (-1, -1), 10),
        ("ROWBACKGROUNDS", (0, 0), (-1, -1), [colors.white, LIGHT]),
        ("GRID", (0, 0), (-1, -1), 0.5, colors.Color(0.85, 0.85, 0.85)),
        ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
        ("LEFTPADDING", (0, 0), (-1, -1), 8),
        ("RIGHTPADDING", (0, 0), (-1, -1), 8),
        ("TOPPADDING", (0, 0), (-1, -1), 6),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 6),
    ]))
    story.append(tbl)
    story.append(Spacer(1, 1*cm))

    if is_synthetic:
        story.append(Paragraph(DISCLAIMER, styles["disclaimer"]))


def _add_executive_summary(story, styles, efficiency_score, energy, water, anomaly, cost):
    story.append(Paragraph("1. Executive Summary", styles["h1"]))
    story.append(Spacer(1, 0.3*cm))

    score = efficiency_score.overall if efficiency_score else "—"
    label = efficiency_score.label if efficiency_score else "—"

    summary_text = (
        f"This report presents the efficiency assessment of the monitored commercial tower. "
        f"The overall Building Efficiency Index is <b>{score}</b> out of 100 ({label}). "
        f"The analysis covers electricity consumption, water usage, HVAC performance, "
        f"anomaly detection, and optimisation opportunities."
    )
    story.append(Paragraph(summary_text, styles["body"]))
    story.append(Spacer(1, 0.4*cm))

    # KPI table
    kpi_rows = [["Metric", "Value"]]
    if energy:
        kpi_rows.append(["Total Electricity Consumption", f"{energy.total_kwh:,.0f} kWh"])
        kpi_rows.append(["Average Daily Consumption", f"{energy.avg_daily_kwh:,.0f} kWh/day"])
        kpi_rows.append(["Estimated Electricity Cost", f"₹{energy.estimated_cost:,.0f}"])
    if water:
        kpi_rows.append(["Total Water Consumption", f"{water.total_kl:,.0f} KL"])
        kpi_rows.append(["Estimated Water Cost", f"₹{water.estimated_cost:,.0f}"])
    if anomaly and anomaly.trained:
        kpi_rows.append(["Anomalies Detected", str(anomaly.total_anomalies)])
        kpi_rows.append(["Critical Anomalies", str(anomaly.critical_count)])
    if cost:
        kpi_rows.append(["Total Resource Cost", f"₹{cost.total_resource_cost:,.0f}"])

    tbl = _build_kpi_table(kpi_rows)
    story.append(tbl)


def _add_efficiency_score_section(story, styles, efficiency_score):
    story.append(Paragraph("2. Building Efficiency Index", styles["h1"]))
    if not efficiency_score:
        story.append(Paragraph("Efficiency score not available.", styles["body"]))
        return

    score_rows = [
        ["Category", "Score", "Weight", "Rating"],
        ["Energy Efficiency",    f"{efficiency_score.energy_score:.1f}/100",    "35%", _rating(efficiency_score.energy_score)],
        ["Water Efficiency",     f"{efficiency_score.water_score:.1f}/100",     "20%", _rating(efficiency_score.water_score)],
        ["HVAC Performance",     f"{efficiency_score.hvac_score:.1f}/100",      "25%", _rating(efficiency_score.hvac_score)],
        ["Operational Efficiency",f"{efficiency_score.operational_score:.1f}/100","20%", _rating(efficiency_score.operational_score)],
        ["OVERALL SCORE",        f"{efficiency_score.overall:.1f}/100",          "100%", efficiency_score.label],
    ]
    tbl = Table(score_rows, colWidths=[7*cm, 3*cm, 2.5*cm, 4.5*cm])
    tbl.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, 0), NAVY),
        ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
        ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
        ("BACKGROUND", (0, -1), (-1, -1), BLUE),
        ("TEXTCOLOR", (0, -1), (-1, -1), colors.white),
        ("FONTNAME", (0, -1), (-1, -1), "Helvetica-Bold"),
        ("ROWBACKGROUNDS", (0, 1), (-1, -2), [colors.white, LIGHT]),
        ("GRID", (0, 0), (-1, -1), 0.5, colors.Color(0.85, 0.85, 0.85)),
        ("ALIGN", (1, 0), (-1, -1), "CENTER"),
        ("FONTSIZE", (0, 0), (-1, -1), 10),
        ("TOPPADDING", (0, 0), (-1, -1), 6),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 6),
        ("LEFTPADDING", (0, 0), (-1, -1), 8),
    ]))
    story.append(tbl)
    story.append(Spacer(1, 0.4*cm))

    if efficiency_score.provisional:
        story.append(Paragraph(f"Note: {efficiency_score.provisional_reason}", styles["note"]))

    for category, expl in efficiency_score.explanations.items():
        story.append(Paragraph(f"<b>{category.title()} Score Methodology:</b> {expl}", styles["body_small"]))
        story.append(Spacer(1, 0.2*cm))


def _add_energy_section(story, styles, energy):
    story.append(Paragraph("3. Energy Consumption Analysis", styles["h1"]))
    if not energy:
        story.append(Paragraph("Energy data not available.", styles["body"]))
        return

    rows = [
        ["Total Electricity", f"{energy.total_kwh:,.0f} kWh"],
        ["Daily Average", f"{energy.avg_daily_kwh:,.0f} kWh/day"],
        ["Monthly Average", f"{energy.avg_monthly_kwh:,.0f} kWh/month"],
        ["Peak Demand", f"{energy.peak_demand_kva:,.0f} kVA"],
        ["HVAC Share", f"{energy.hvac_pct:.1f}%"],
        ["Weekday Average", f"{energy.weekday_avg:,.0f} kWh/day"],
        ["Weekend Average", f"{energy.weekend_avg:,.0f} kWh/day"],
        ["Estimated Cost", f"₹{energy.estimated_cost:,.0f}"],
    ]
    story.append(_build_kpi_table([["Metric", "Value"]] + rows))

    if energy.period_comparison:
        pc = energy.period_comparison
        direction = "higher" if pc["change_pct"] > 0 else "lower"
        story.append(Spacer(1, 0.3*cm))
        story.append(Paragraph(
            f"Period Comparison: Last 30 days ({pc['current_period']:,.0f} kWh) vs "
            f"prior 30 days ({pc['previous_period']:,.0f} kWh) — "
            f"{abs(pc['change_pct']):.1f}% {direction}.",
            styles["body"]
        ))


def _add_water_section(story, styles, water):
    story.append(Paragraph("4. Water Consumption Analysis", styles["h1"]))
    if not water:
        story.append(Paragraph("Water data not available.", styles["body"]))
        return

    rows = [
        ["Total Water", f"{water.total_kl:,.0f} KL"],
        ["Daily Average", f"{water.avg_daily_kl:,.0f} KL/day"],
        ["Monthly Average", f"{water.avg_monthly_kl:,.0f} KL/month"],
        ["Per-Occupant", f"{water.per_occupant_avg*1000:.1f} L/person/day"],
        ["Potential Leak Days", str(water.potential_leak_days)],
        ["Estimated Cost", f"₹{water.estimated_cost:,.0f}"],
    ]
    story.append(_build_kpi_table([["Metric", "Value"]] + rows))

    if water.potential_leak_days > 3:
        story.append(Spacer(1, 0.3*cm))
        story.append(Paragraph(
            f"⚠ Potential leak indicator: {water.potential_leak_days} days of elevated water "
            f"consumption during low-occupancy periods. Physical inspection recommended. "
            f"Note: ML detection alone does not confirm a leak.",
            styles["warning_text"]
        ))


def _add_hvac_section(story, styles, hvac):
    story.append(Paragraph("5. HVAC Performance Analysis", styles["h1"]))
    if not hvac:
        story.append(Paragraph("HVAC data not available.", styles["body"]))
        return

    rows = [
        ["Total HVAC Energy", f"{hvac.total_hvac_kwh:,.0f} kWh"],
        ["HVAC Share of Electricity", f"{hvac.hvac_share_pct:.1f}%"],
        ["Average Daily HVAC", f"{hvac.avg_daily_hvac_kwh:,.0f} kWh/day"],
        ["Avg Indoor Temperature", f"{hvac.avg_indoor_temp:.1f} °C"],
        ["Avg Outdoor Temperature", f"{hvac.avg_outdoor_temp:.1f} °C"],
        ["After-Hours Operation Days", str(hvac.after_hours_days)],
        ["Temp–HVAC Correlation", f"{hvac.temp_correlation:.2f}"],
    ]
    story.append(_build_kpi_table([["Metric", "Value"]] + rows))

    if hvac.efficiency_flags:
        story.append(Spacer(1, 0.3*cm))
        story.append(Paragraph("HVAC Efficiency Flags:", styles["h2"]))
        for flag in hvac.efficiency_flags:
            story.append(Paragraph(f"• {flag}", styles["bullet"]))


def _add_anomaly_section(story, styles, anomaly_result):
    story.append(Paragraph("6. Anomaly Detection Findings", styles["h1"]))
    if not anomaly_result or not anomaly_result.trained:
        story.append(Paragraph("Anomaly detection not available.", styles["body"]))
        return

    story.append(Paragraph(
        f"Isolation Forest detected <b>{anomaly_result.total_anomalies}</b> anomalies in the monitoring period.",
        styles["body"]
    ))
    story.append(Spacer(1, 0.3*cm))

    sev_rows = [
        ["Severity", "Count"],
        ["Critical", str(anomaly_result.critical_count)],
        ["High",     str(anomaly_result.high_count)],
        ["Medium",   str(anomaly_result.medium_count)],
        ["Low",      str(anomaly_result.low_count)],
    ]
    story.append(_build_kpi_table(sev_rows))

    # Top anomalies
    if anomaly_result.anomaly_records is not None and len(anomaly_result.anomaly_records) > 0:
        story.append(Spacer(1, 0.4*cm))
        story.append(Paragraph("Top Anomalies:", styles["h2"]))
        top = anomaly_result.anomaly_records.head(5)
        an_rows = [["Date", "System", "Severity", "Deviation %", "Explanation"]]
        for _, row in top.iterrows():
            ts = str(row.get("timestamp", ""))[:10]
            an_rows.append([
                ts,
                str(row.get("anomaly_system", "")),
                str(row.get("anomaly_severity", "")),
                f"{row.get('anomaly_deviation_pct', 0):.1f}%",
                str(row.get("anomaly_explanation", ""))[:80],
            ])
        tbl = Table(an_rows, colWidths=[2.5*cm, 2.5*cm, 2*cm, 2.5*cm, 7.5*cm])
        tbl.setStyle(TableStyle([
            ("BACKGROUND", (0, 0), (-1, 0), NAVY),
            ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
            ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
            ("FONTSIZE", (0, 0), (-1, -1), 8),
            ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, LIGHT]),
            ("GRID", (0, 0), (-1, -1), 0.5, colors.Color(0.85, 0.85, 0.85)),
            ("VALIGN", (0, 0), (-1, -1), "TOP"),
            ("TOPPADDING", (0, 0), (-1, -1), 4),
            ("BOTTOMPADDING", (0, 0), (-1, -1), 4),
        ]))
        story.append(tbl)


def _add_recommendations_section(story, styles, recommendations):
    story.append(Paragraph("7. Optimisation Recommendations", styles["h1"]))
    if not recommendations:
        story.append(Paragraph("No recommendations generated.", styles["body"]))
        return

    story.append(Paragraph(
        f"{len(recommendations)} recommendations have been generated based on data analysis.",
        styles["body"]
    ))
    story.append(Spacer(1, 0.3*cm))

    for i, rec in enumerate(recommendations[:10], 1):
        story.append(Paragraph(f"Recommendation {i}: {rec.title}", styles["h2"]))
        rec_data = [
            ["Category",     rec.category],
            ["Priority",     rec.priority],
            ["Time Horizon", rec.horizon],
            ["Confidence",   rec.confidence],
            ["Est. Annual Saving", f"₹{rec.annual_saving:,.0f}"],
        ]
        tbl = Table(rec_data, colWidths=[4*cm, 13*cm])
        tbl.setStyle(TableStyle([
            ("BACKGROUND", (0, 0), (0, -1), LIGHT),
            ("FONTNAME", (0, 0), (0, -1), "Helvetica-Bold"),
            ("FONTSIZE", (0, 0), (-1, -1), 9),
            ("GRID", (0, 0), (-1, -1), 0.5, colors.Color(0.85, 0.85, 0.85)),
            ("TOPPADDING", (0, 0), (-1, -1), 4),
            ("BOTTOMPADDING", (0, 0), (-1, -1), 4),
            ("LEFTPADDING", (0, 0), (-1, -1), 6),
        ]))
        story.append(tbl)
        story.append(Spacer(1, 0.2*cm))
        story.append(Paragraph(f"<b>Recommendation:</b> {rec.recommendation}", styles["body_small"]))
        story.append(Paragraph(f"<b>Evidence:</b> {rec.supporting_evidence}", styles["body_small"]))
        story.append(Paragraph(f"<b>Savings Formula:</b> {rec.savings_formula}", styles["body_small"]))
        story.append(Spacer(1, 0.4*cm))


def _add_financial_section(story, styles, cost_summary, recommendations):
    story.append(Paragraph("8. Financial Summary", styles["h1"]))
    if not cost_summary:
        story.append(Paragraph("Cost data not available.", styles["body"]))
        return

    rows = [
        ["Total Electricity Cost", f"₹{cost_summary.total_electricity_cost:,.0f}"],
        ["Total Water Cost",       f"₹{cost_summary.total_water_cost:,.0f}"],
        ["Demand Charges",         f"₹{cost_summary.demand_charge_estimate:,.0f}"],
        ["Total Resource Cost",    f"₹{cost_summary.total_resource_cost:,.0f}"],
        ["Avg Monthly Cost",       f"₹{cost_summary.avg_monthly_total_cost:,.0f}"],
        ["Avoidable Annual Cost",  f"₹{cost_summary.avoidable_annual_cost:,.0f} (est.)"],
    ]
    story.append(_build_kpi_table([["Item", "Amount"]] + rows))

    if recommendations:
        total_savings = sum(r.annual_saving for r in recommendations)
        story.append(Spacer(1, 0.3*cm))
        story.append(Paragraph(
            f"Total estimated annual savings from all recommendations: "
            f"<b>₹{total_savings:,.0f}</b> (estimated potential, not guaranteed).",
            styles["body"]
        ))


def _add_model_performance(story, styles, energy_model, water_model):
    story.append(Paragraph("9. ML Model Performance", styles["h1"]))
    rows = [["Model", "Target", "MAE", "RMSE", "R²"]]
    for label, model in [("Electricity", energy_model), ("Water", water_model)]:
        if model and model.trained:
            best_m = model.metrics.get(model.best_model_name, {})
            rows.append([
                model.best_model_name, label,
                str(best_m.get("MAE", "—")),
                str(best_m.get("RMSE", "—")),
                str(best_m.get("R2", "—")),
            ])
        else:
            rows.append(["—", label, "N/A", "N/A", "N/A"])

    tbl = Table(rows, colWidths=[5*cm, 3*cm, 2.5*cm, 2.5*cm, 2.5*cm])
    tbl.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, 0), NAVY),
        ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
        ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
        ("FONTSIZE", (0, 0), (-1, -1), 10),
        ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, LIGHT]),
        ("GRID", (0, 0), (-1, -1), 0.5, colors.Color(0.85, 0.85, 0.85)),
        ("ALIGN", (2, 0), (-1, -1), "CENTER"),
        ("TOPPADDING", (0, 0), (-1, -1), 6),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 6),
    ]))
    story.append(tbl)


def _add_data_quality_section(story, styles, dqs: float):
    story.append(Paragraph("10. Data Quality Assessment", styles["h1"]))
    story.append(Paragraph(
        f"Data Quality Score: <b>{dqs:.1f} / 100</b>  ({_rating(dqs)})",
        styles["body"]
    ))
    story.append(Spacer(1, 0.2*cm))
    story.append(Paragraph(
        "Data quality was assessed across completeness, timestamp integrity, "
        "duplicate detection, and value validity.",
        styles["body"]
    ))


def _add_methodology(story, styles):
    story.append(Paragraph("11. Methodology and Limitations", styles["h1"]))
    text = (
        "Machine Learning Models: Scikit-learn RandomForestRegressor and GradientBoostingRegressor "
        "are used for consumption prediction with time-aware train/test splitting. "
        "Isolation Forest is used for anomaly detection with 5% contamination rate. "
        "<br/><br/>"
        "Efficiency Scoring: The Building Efficiency Index is a weighted composite of "
        "energy intensity, water intensity, HVAC share, and operational discipline sub-scores. "
        "It is NOT an official certification (e.g., GRIHA, LEED, BEE). "
        "<br/><br/>"
        "Limitations: Scores are based solely on the uploaded/synthetic dataset. "
        "Physical building factors, equipment age, and tenant behaviour are not fully captured. "
        "Financial estimates use stated assumptions and must be verified before decision-making. "
        "ML anomaly detection flags potential issues — physical inspection is always required. "
        "<br/><br/>"
        "Synthetic Data: Where synthetic data was used, all values are computer-generated "
        "for demonstration purposes only."
    )
    story.append(Paragraph(text, styles["body"]))
    story.append(Spacer(1, 0.5*cm))
    story.append(Paragraph(DISCLAIMER, styles["disclaimer"]))


# ---------------------------------------------------------------------------
# Shared helpers
# ---------------------------------------------------------------------------

def _build_kpi_table(rows):
    tbl = Table(rows, colWidths=[8*cm, 9*cm])
    tbl.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, 0), NAVY),
        ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
        ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
        ("FONTSIZE", (0, 0), (-1, -1), 10),
        ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, LIGHT]),
        ("GRID", (0, 0), (-1, -1), 0.5, colors.Color(0.85, 0.85, 0.85)),
        ("TOPPADDING", (0, 0), (-1, -1), 6),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 6),
        ("LEFTPADDING", (0, 0), (-1, -1), 8),
    ]))
    return tbl


def _rating(score) -> str:
    if score is None or score == "—":
        return "—"
    s = float(score)
    if s >= 90: return "Excellent"
    if s >= 75: return "Good"
    if s >= 60: return "Moderate"
    if s >= 40: return "Poor"
    return "Critical"


def _build_styles():
    base = getSampleStyleSheet()
    styles = {}

    def add(name, **kwargs):
        styles[name] = ParagraphStyle(name=name, **kwargs)

    add("title_main", fontName="Helvetica-Bold", fontSize=28,
        textColor=NAVY, alignment=TA_CENTER, spaceAfter=8)
    add("subtitle", fontName="Helvetica", fontSize=14,
        textColor=GREY, alignment=TA_CENTER, spaceAfter=20)
    add("section_title", fontName="Helvetica-Bold", fontSize=16,
        textColor=NAVY, alignment=TA_CENTER, spaceAfter=12)
    add("h1", fontName="Helvetica-Bold", fontSize=14,
        textColor=NAVY, spaceBefore=12, spaceAfter=8)
    add("h2", fontName="Helvetica-Bold", fontSize=11,
        textColor=BLUE, spaceBefore=8, spaceAfter=4)
    add("body", fontName="Helvetica", fontSize=10,
        textColor=colors.Color(0.1, 0.1, 0.1), leading=14, spaceAfter=4)
    add("body_small", fontName="Helvetica", fontSize=9,
        textColor=colors.Color(0.2, 0.2, 0.2), leading=13, spaceAfter=3)
    add("bullet", fontName="Helvetica", fontSize=10,
        textColor=colors.Color(0.1, 0.1, 0.1), leading=14,
        leftIndent=15, spaceAfter=3)
    add("note", fontName="Helvetica-Oblique", fontSize=9,
        textColor=GREY, spaceAfter=4)
    add("disclaimer", fontName="Helvetica-Oblique", fontSize=8,
        textColor=GREY, leading=12, spaceAfter=6,
        borderPad=6, borderColor=AMBER, borderWidth=0.5)
    add("warning_text", fontName="Helvetica", fontSize=10,
        textColor=colors.Color(0.7, 0.3, 0), spaceAfter=4, leading=14)

    return styles


def _add_page_number(canvas, doc):
    """Add footer with page number and app name."""
    canvas.saveState()
    canvas.setFont("Helvetica", 8)
    canvas.setFillColor(GREY)
    canvas.drawString(2*cm, 1*cm, "TowerIQ | Commercial Tower Efficiency Platform | Yantrayuv Assignment")
    canvas.drawRightString(A4[0] - 2*cm, 1*cm, f"Page {doc.page}")
    canvas.restoreState()
