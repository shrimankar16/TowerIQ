"""
TowerIQ — Recommendation Rule Definitions
Data-driven and rule-based conditions that trigger recommendations.
"""

from dataclasses import dataclass, field
from typing import List, Optional


@dataclass
class RecommendationTemplate:
    id: str
    title: str
    category: str           # Energy / HVAC / Water / Operational
    priority: str           # High / Medium / Low
    horizon: str            # Immediate / Short-term / Medium-term / Long-term
    implementation_difficulty: str  # Easy / Medium / Hard
    problem_description: str
    recommendation_text: str
    expected_impact: str
    confidence: str
    # Trigger thresholds
    trigger_condition: str  # Human-readable condition
    baseline_reduction_pct: float
    applicable_unit: str    # "kWh" or "KL"
    applicable_days: int    # days/year the saving applies


RECOMMENDATION_TEMPLATES: List[RecommendationTemplate] = [
    # ------------------------------------------------------------------ Energy
    RecommendationTemplate(
        id="E001",
        title="Reduce After-Hours Electricity Consumption",
        category="Energy",
        priority="High",
        horizon="Immediate (0–7 days)",
        implementation_difficulty="Easy",
        problem_description=(
            "Electricity consumption during non-operating hours is elevated above "
            "the historical baseline, indicating unnecessary loads left running."
        ),
        recommendation_text=(
            "Implement automated shutdown schedules for non-essential loads "
            "(lighting, workstation power strips, AV equipment) during non-operating hours. "
            "Install occupancy sensors in common areas."
        ),
        expected_impact="10–20% reduction in after-hours electricity consumption.",
        confidence="High",
        trigger_condition="after_hours_pct > 20%",
        baseline_reduction_pct=0.15,
        applicable_unit="kWh",
        applicable_days=250,
    ),
    RecommendationTemplate(
        id="E002",
        title="Investigate Anomalous Electricity Spikes",
        category="Energy",
        priority="High",
        horizon="Immediate (0–7 days)",
        implementation_difficulty="Easy",
        problem_description=(
            "Multiple anomalous electricity spikes have been detected that deviate "
            "significantly from the expected consumption baseline."
        ),
        recommendation_text=(
            "Identify the equipment responsible for spikes by reviewing sub-meter data "
            "or reviewing the anomaly timeline. Check for faulty equipment, unscheduled "
            "high-load operations, or meter errors."
        ),
        expected_impact="Elimination of avoidable consumption during identified spike events.",
        confidence="High",
        trigger_condition="critical_anomalies > 2",
        baseline_reduction_pct=0.08,
        applicable_unit="kWh",
        applicable_days=365,
    ),
    RecommendationTemplate(
        id="E003",
        title="Optimise Weekend Energy Profile",
        category="Energy",
        priority="Medium",
        horizon="Short-term (1–3 months)",
        implementation_difficulty="Easy",
        problem_description=(
            "Weekend electricity consumption is disproportionately high relative to "
            "occupancy levels, suggesting inefficient scheduling."
        ),
        recommendation_text=(
            "Review and adjust BMS (Building Management System) schedules for weekends. "
            "Reduce lighting levels, adjust HVAC setbacks, and ensure non-essential "
            "equipment is on timed shutdown."
        ),
        expected_impact="8–15% reduction in weekend energy consumption.",
        confidence="Medium",
        trigger_condition="weekend_ratio > 0.6",
        baseline_reduction_pct=0.12,
        applicable_unit="kWh",
        applicable_days=104,
    ),
    RecommendationTemplate(
        id="E004",
        title="Install LED Lighting Upgrade",
        category="Energy",
        priority="Medium",
        horizon="Medium-term (3–6 months)",
        implementation_difficulty="Medium",
        problem_description=(
            "Lighting typically accounts for 15–25% of commercial building electricity. "
            "If legacy lighting is in use, significant savings are achievable."
        ),
        recommendation_text=(
            "Replace remaining non-LED fixtures with LED equivalents. "
            "Combine with daylight sensors and dimming controls in perimeter zones."
        ),
        expected_impact="40–60% reduction in lighting energy consumption.",
        confidence="Medium",
        trigger_condition="general_improvement",
        baseline_reduction_pct=0.10,
        applicable_unit="kWh",
        applicable_days=250,
    ),
    # ------------------------------------------------------------------ HVAC
    RecommendationTemplate(
        id="H001",
        title="Reduce HVAC After-Hours Operation",
        category="HVAC",
        priority="High",
        horizon="Immediate (0–7 days)",
        implementation_difficulty="Easy",
        problem_description=(
            "HVAC systems are operating outside normal building hours, consuming "
            "energy with minimal occupancy benefit."
        ),
        recommendation_text=(
            "Review BMS HVAC scheduling. Set pre-cooling/pre-heating to begin "
            "30–60 minutes before building opens. Implement automatic shutdown "
            "30 minutes after last occupant exit, using occupancy data."
        ),
        expected_impact="12–18% reduction in total HVAC energy consumption.",
        confidence="High",
        trigger_condition="after_hours_days > 10",
        baseline_reduction_pct=0.15,
        applicable_unit="kWh",
        applicable_days=250,
    ),
    RecommendationTemplate(
        id="H002",
        title="Review HVAC Temperature Setpoints",
        category="HVAC",
        priority="Medium",
        horizon="Short-term (1–3 months)",
        implementation_difficulty="Easy",
        problem_description=(
            "Indoor temperature deviates from recommended comfort setpoints, "
            "potentially indicating over-cooling or unnecessary heating."
        ),
        recommendation_text=(
            "Set cooling setpoint to 24–26°C in summer and 22–24°C in winter. "
            "Implement dead-band control to prevent simultaneous heating and cooling. "
            "Review zone-level controls."
        ),
        expected_impact="5–10% HVAC energy reduction.",
        confidence="Medium",
        trigger_condition="indoor_temp_variance > 2",
        baseline_reduction_pct=0.07,
        applicable_unit="kWh",
        applicable_days=250,
    ),
    RecommendationTemplate(
        id="H003",
        title="Schedule HVAC Preventive Maintenance",
        category="HVAC",
        priority="High",
        horizon="Short-term (1–3 months)",
        implementation_difficulty="Medium",
        problem_description=(
            "HVAC energy consumption has increased over the monitoring period, "
            "which may indicate equipment degradation, dirty filters, or refrigerant issues."
        ),
        recommendation_text=(
            "Schedule comprehensive HVAC maintenance: coil cleaning, filter replacement, "
            "refrigerant check, belt/drive inspection, and controls calibration."
        ),
        expected_impact="8–15% HVAC efficiency improvement.",
        confidence="Medium",
        trigger_condition="hvac_trend_increasing",
        baseline_reduction_pct=0.10,
        applicable_unit="kWh",
        applicable_days=365,
    ),
    RecommendationTemplate(
        id="H004",
        title="Optimise HVAC for Occupancy-Based Control",
        category="HVAC",
        priority="Medium",
        horizon="Medium-term (3–6 months)",
        implementation_difficulty="Hard",
        problem_description=(
            "HVAC operation does not appear to closely track occupancy patterns, "
            "resulting in conditioning of under-occupied spaces."
        ),
        recommendation_text=(
            "Integrate occupancy sensors with the BMS to implement demand-controlled "
            "HVAC operations. Zone-level controls with VAV (Variable Air Volume) systems "
            "can reduce HVAC consumption by 20–30% in partially occupied floors."
        ),
        expected_impact="15–25% HVAC energy reduction.",
        confidence="Medium",
        trigger_condition="hvac_occupancy_correlation < 0.5",
        baseline_reduction_pct=0.20,
        applicable_unit="kWh",
        applicable_days=250,
    ),
    # ------------------------------------------------------------------ Water
    RecommendationTemplate(
        id="W001",
        title="Investigate Potential Water Leak",
        category="Water",
        priority="High",
        horizon="Immediate (0–7 days)",
        implementation_difficulty="Easy",
        problem_description=(
            "Unusually high water consumption during low-occupancy periods has been "
            "detected, which may indicate a leak or unscheduled water-intensive operation."
        ),
        recommendation_text=(
            "Inspect water meters during non-operating hours. Check irrigation systems, "
            "cooling tower blowdown, and plumbing fixtures on floors with unusual readings. "
            "Note: ML detection flags potential issues — physical inspection is required to confirm."
        ),
        expected_impact="Elimination of water wastage if a leak is confirmed.",
        confidence="Medium",
        trigger_condition="potential_leak_days > 3",
        baseline_reduction_pct=0.20,
        applicable_unit="KL",
        applicable_days=365,
    ),
    RecommendationTemplate(
        id="W002",
        title="Install Low-Flow Plumbing Fixtures",
        category="Water",
        priority="Medium",
        horizon="Medium-term (3–6 months)",
        implementation_difficulty="Medium",
        problem_description=(
            "Per-occupant water consumption is above efficiency benchmarks, "
            "suggesting opportunities for fixture-level water savings."
        ),
        recommendation_text=(
            "Install low-flow faucets (< 6 L/min), dual-flush toilets, and "
            "waterless urinals in restrooms. These typically reduce water use by 20–40%."
        ),
        expected_impact="20–35% reduction in restroom water consumption.",
        confidence="High",
        trigger_condition="water_per_occupant > 60",
        baseline_reduction_pct=0.25,
        applicable_unit="KL",
        applicable_days=250,
    ),
    RecommendationTemplate(
        id="W003",
        title="Optimise Weekend Water Scheduling",
        category="Water",
        priority="Low",
        horizon="Short-term (1–3 months)",
        implementation_difficulty="Easy",
        problem_description=(
            "Weekend water consumption is elevated relative to occupancy, "
            "potentially due to unscheduled irrigation or equipment operation."
        ),
        recommendation_text=(
            "Review automated irrigation schedules. Restrict irrigation to morning hours "
            "before 8 AM. Check cooling tower and water-cooled equipment schedules."
        ),
        expected_impact="10–15% reduction in weekend water usage.",
        confidence="Medium",
        trigger_condition="weekend_water_ratio > 0.7",
        baseline_reduction_pct=0.12,
        applicable_unit="KL",
        applicable_days=104,
    ),
    # ------------------------------------------------------------------ Operational
    RecommendationTemplate(
        id="O001",
        title="Implement Real-Time Energy Sub-Metering",
        category="Operational",
        priority="Medium",
        horizon="Medium-term (3–6 months)",
        implementation_difficulty="Hard",
        problem_description=(
            "Current monitoring is at the building level, limiting the ability "
            "to identify specific floors, equipment, or systems driving consumption."
        ),
        recommendation_text=(
            "Install sub-meters for major load categories (HVAC, lighting, lifts, "
            "data centre, cafeteria). Connect to a real-time energy management platform. "
            "This enables granular fault detection and targeted optimisation."
        ),
        expected_impact="Enables 10–20% additional savings through targeted optimisation.",
        confidence="High",
        trigger_condition="general_improvement",
        baseline_reduction_pct=0.05,
        applicable_unit="kWh",
        applicable_days=365,
    ),
    RecommendationTemplate(
        id="O002",
        title="Establish Energy and Water KPI Targets",
        category="Operational",
        priority="Low",
        horizon="Short-term (1–3 months)",
        implementation_difficulty="Easy",
        problem_description=(
            "No clear consumption reduction targets appear to be in place, "
            "making it difficult to measure progress or drive accountability."
        ),
        recommendation_text=(
            "Define monthly energy intensity targets (kWh/occupant/day and kWh/sqft/month). "
            "Track against targets in a dashboard. Set a 5–10% annual reduction goal."
        ),
        expected_impact="Management focus typically drives 5–8% consumption reduction.",
        confidence="Medium",
        trigger_condition="general_improvement",
        baseline_reduction_pct=0.05,
        applicable_unit="kWh",
        applicable_days=365,
    ),
]
