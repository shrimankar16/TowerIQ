"""
TowerIQ — Application Configuration
Centralizes all configurable parameters, constants, and defaults.
"""

import os
from dataclasses import dataclass, field
from typing import Dict, List


# ---------------------------------------------------------------------------
# Application metadata
# ---------------------------------------------------------------------------
APP_NAME = "TowerIQ"
APP_VERSION = "1.0.0"
APP_SUBTITLE = "Commercial Tower Efficiency Intelligence Platform"
ORGANIZATION = "Yantrayuv Assignment"

# ---------------------------------------------------------------------------
# Directory paths (relative to project root)
# ---------------------------------------------------------------------------
BASE_DIR = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
DATA_DIR = os.path.join(BASE_DIR, "data")
DEMO_DATA_DIR = os.path.join(DATA_DIR, "demo")
TEMPLATES_DIR = os.path.join(DATA_DIR, "templates")
MODELS_DIR = os.path.join(BASE_DIR, "models")
ASSETS_DIR = os.path.join(BASE_DIR, "assets")
DB_PATH = os.environ.get("TOWERIQ_DB_PATH", os.path.join(BASE_DIR, "toweriq.db"))

# ---------------------------------------------------------------------------
# Upload limits
# ---------------------------------------------------------------------------
MAX_UPLOAD_SIZE_MB = 50
MAX_UPLOAD_SIZE_BYTES = MAX_UPLOAD_SIZE_MB * 1024 * 1024

# ---------------------------------------------------------------------------
# Synthetic data defaults
# ---------------------------------------------------------------------------
SYNTHETIC_BUILDING = {
    "name": "Meridian Commercial Tower",
    "floors": 25,
    "total_area_sqft": 400_000,
    "peak_occupancy": 2500,
    "address": "123 Innovation Boulevard, Tech City",
    "year_built": 2012,
    "last_renovation": 2019,
}

# ---------------------------------------------------------------------------
# Default tariffs
# ---------------------------------------------------------------------------
DEFAULT_ELECTRICITY_TARIFF = 8.5   # INR per kWh
DEFAULT_WATER_TARIFF = 45.0        # INR per KL (kiloliter)
DEFAULT_DEMAND_CHARGE = 350.0      # INR per kVA/month

# ---------------------------------------------------------------------------
# Efficiency scoring weights
# ---------------------------------------------------------------------------
EFFICIENCY_WEIGHTS: Dict[str, float] = {
    "energy": 0.35,
    "water": 0.20,
    "hvac": 0.25,
    "operational": 0.20,
}

# Score bands
SCORE_BANDS = [
    (90, 100, "Excellent", "#16a34a"),
    (75, 90,  "Good",      "#65a30d"),
    (60, 75,  "Moderate",  "#d97706"),
    (40, 60,  "Poor",      "#ea580c"),
    (0,  40,  "Critical",  "#dc2626"),
]

# ---------------------------------------------------------------------------
# Anomaly detection settings
# ---------------------------------------------------------------------------
ANOMALY_CONTAMINATION = 0.05   # 5 % expected anomaly rate
ANOMALY_SEVERITY_THRESHOLDS = {
    "critical": 50,   # > 50 % deviation
    "high":     25,   # > 25 % deviation
    "medium":   10,   # > 10 % deviation
    "low":       0,
}

# ---------------------------------------------------------------------------
# Standard column schema
# ---------------------------------------------------------------------------
STANDARD_COLUMNS = [
    "timestamp",
    "electricity_kwh",
    "water_kl",
    "hvac_kwh",
    "hvac_hours",
    "indoor_temp_c",
    "outdoor_temp_c",
    "humidity_pct",
    "occupancy",
    "operating_hours",
    "equipment_load_kw",
    "peak_demand_kva",
    "electricity_tariff",
    "water_tariff",
]

REQUIRED_COLUMNS = ["timestamp", "electricity_kwh"]

# ---------------------------------------------------------------------------
# Model training parameters
# ---------------------------------------------------------------------------
MIN_TRAINING_ROWS = 60       # Minimum rows needed to train any model
TIME_SERIES_TEST_FRAC = 0.2  # Last 20 % used for validation

# ---------------------------------------------------------------------------
# UI palette (used in Streamlit pages)
# ---------------------------------------------------------------------------
COLORS = {
    "primary":   "#1e3a5f",
    "secondary": "#2563eb",
    "accent":    "#0ea5e9",
    "success":   "#16a34a",
    "warning":   "#d97706",
    "danger":    "#dc2626",
    "neutral":   "#6b7280",
    "bg_light":  "#f8fafc",
    "bg_card":   "#ffffff",
    "text":      "#1e293b",
    "text_muted":"#64748b",
}

PLOTLY_TEMPLATE = "plotly_white"

# ---------------------------------------------------------------------------
# Recommendation categories and time horizons
# ---------------------------------------------------------------------------
RECOMMENDATION_CATEGORIES = ["Energy", "HVAC", "Water", "Operational"]
RECOMMENDATION_HORIZONS   = ["Immediate (0–7 days)", "Short-term (1–3 months)",
                               "Medium-term (3–6 months)", "Long-term (6+ months)"]
RECOMMENDATION_PRIORITIES  = ["High", "Medium", "Low"]
CONFIDENCE_LEVELS          = ["High", "Medium", "Low"]
