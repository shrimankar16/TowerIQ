# TowerIQ — Commercial Tower Efficiency Intelligence Platform

> **Yantrayuv Assignment Submission**  
> An end-to-end ML-powered building energy management and efficiency optimisation platform.

## 🚀 Live Demo

**[Launch TowerIQ App →](https://toweriq.streamlit.app/)**

The application is deployed and accessible at: **https://toweriq.streamlit.app/**

---

## Table of Contents

1. [Project Overview](#project-overview)
2. [Problem Statement](#problem-statement)
3. [Objectives](#objectives)
4. [Features](#features)
5. [Architecture](#architecture)
6. [Machine Learning Methodology](#machine-learning-methodology)
7. [Dataset Description](#dataset-description)
8. [Installation](#installation)
9. [Running Locally](#running-locally)
10. [Demo Mode](#demo-mode)
11. [Uploading Real Data](#uploading-real-data)
12. [Running Tests](#running-tests)
13. [Docker Instructions](#docker-instructions)
14. [Cloud Deployment](#cloud-deployment)
15. [Limitations](#limitations)
16. [Future Improvements](#future-improvements)

---

## Project Overview

**TowerIQ** is a complete, production-ready ML application that analyses commercial building operational data to:

- Assess overall building energy and water efficiency
- Detect anomalous consumption patterns using Isolation Forest
- Predict future electricity and water consumption (Random Forest / Gradient Boosting)
- Score building efficiency on a transparent 0–100 scale
- Generate prioritised, explainable optimisation recommendations
- Estimate potential cost and resource savings
- Produce downloadable PDF efficiency assessment reports

The application is built on **Streamlit**, **Scikit-learn**, **Plotly**, and **SQLite**, and is fully containerised for deployment.

---

## Problem Statement

Commercial towers consume substantial electricity, water, and other resources through HVAC systems, elevators, lighting, pumps, ventilation, and electrical equipment. Consumption data is frequently monitored independently, making it difficult to:

- Identify inefficiencies and abnormal consumption
- Assess overall building efficiency
- Predict future resource usage
- Generate evidence-backed optimisation strategies

TowerIQ addresses all of these challenges in a single integrated platform.

---

## Objectives

1. Analyse operational and consumption data from commercial buildings
2. Assess overall building efficiency with an explainable scoring framework
3. Detect anomalous consumption patterns using unsupervised ML
4. Predict future consumption using supervised ML models
5. Identify HVAC inefficiencies and equipment underperformance indicators
6. Generate ranked, evidence-backed optimisation recommendations
7. Quantify estimated cost and resource savings with transparent assumptions
8. Produce a comprehensive, downloadable PDF efficiency report

---

## Features

### Core Analytics
- ⚡ **Energy Analytics** — Total consumption, daily/monthly trends, peak demand, weekday/weekend comparison, HVAC share, energy intensity
- 💧 **Water Analytics** — Daily/monthly trends, per-occupant usage, potential leak indicators
- ❄️ **HVAC Analytics** — Runtime analysis, temperature correlation, after-hours detection, efficiency flags

### Machine Learning
- 🤖 **Electricity Prediction** — Linear Regression, Random Forest, Gradient Boosting with time-aware validation
- 💧 **Water Prediction** — Regression models with occupancy and temporal features
- 🚨 **Anomaly Detection** — Isolation Forest with severity classification (Low/Medium/High/Critical)
- 📅 **7-day and 30-day Forecasting** — Extrapolates trends from trained models

### Efficiency & Recommendations
- 📊 **Building Efficiency Index** — Configurable weighted scoring across Energy, Water, HVAC, Operational categories
- 🎯 **Recommendation Engine** — 13+ recommendation templates combining ML outputs, statistical analysis, and rule-based logic with savings estimates
- 💰 **Cost Estimation** — Transparent financial calculations with formulas and assumptions

### Data & Reporting
- 📋 **PDF Report Generator** — 11-section professional report using ReportLab
- 📊 **Excel/CSV Exports** — Full dataset, analytics, anomalies, recommendations
- 🗄️ **SQLite Persistence** — Dataset metadata, anomaly results, efficiency scores, report history
- ✅ **Data Quality Assessment** — Completeness, timestamps, duplicates, negatives scored 0–100

### Demo & Upload
- 🔄 **Demo Mode** — 365 days of realistic synthetic building data with injected anomalies
- 📂 **Upload Mode** — CSV/Excel upload with column mapping, validation, and cleaning

---

## Architecture

```
toweriq/
├── app.py                          # Main Streamlit entry point
├── pages/
│   ├── 1_Executive_Overview.py     # Landing dashboard with KPIs and insights
│   ├── 2_Energy_Analytics.py       # Energy trends, ML predictions, forecasting
│   ├── 3_Water_Analytics.py        # Water trends and leak indicators
│   ├── 4_HVAC_Analytics.py         # HVAC performance and temperature analysis
│   ├── 5_Anomaly_Detection.py      # Isolation Forest anomaly dashboard
│   ├── 6_Optimization_Recommendations.py  # Ranked recommendations with savings
│   ├── 7_Data_Management.py        # Data quality, exports, templates, DB history
│   └── 8_Report_Generator.py       # PDF and Excel report generation
│
├── src/
│   ├── data/
│   │   ├── loader.py               # Data loading (demo / CSV / Excel)
│   │   ├── validation.py           # Schema validation and quality scoring
│   │   ├── preprocessing.py        # Cleaning, imputation, feature extraction
│   │   └── synthetic_data.py       # 365-day synthetic building data generator
│   │
│   ├── features/
│   │   └── feature_engineering.py  # Feature matrices for ML models
│   │
│   ├── models/
│   │   ├── energy_prediction.py    # Electricity regression + forecasting
│   │   ├── water_prediction.py     # Water regression
│   │   ├── anomaly_detection.py    # Isolation Forest
│   │   └── model_evaluation.py     # MAE, RMSE, R² metrics
│   │
│   ├── analytics/
│   │   ├── energy_analytics.py     # Energy KPIs and trends
│   │   ├── water_analytics.py      # Water KPIs and leak indicators
│   │   ├── hvac_analytics.py       # HVAC performance analysis
│   │   ├── efficiency_scoring.py   # Building Efficiency Index
│   │   └── cost_calculation.py     # Cost and savings estimation
│   │
│   ├── recommendations/
│   │   ├── recommendation_engine.py  # Rule + ML recommendation generation
│   │   └── recommendation_rules.py   # 13 recommendation templates
│   │
│   ├── database/
│   │   └── db.py                   # SQLite ORM with SQLAlchemy
│   │
│   ├── reporting/
│   │   └── pdf_report.py           # 11-section ReportLab PDF generator
│   │
│   └── utils/
│       ├── config.py               # App-wide constants and configuration
│       ├── helpers.py              # Formatting, file I/O, statistical helpers
│       └── charts.py              # Plotly chart factory functions
│
├── data/
│   ├── demo/synthetic_demo.csv     # Pre-generated 365-day demo dataset
│   └── templates/sample_template.csv  # Upload template
│
├── tests/                          # 64 pytest tests
├── models/                         # Serialised ML model files (.pkl)
├── requirements.txt
├── Dockerfile
├── docker-compose.yml
└── .env.example
```

---

## Machine Learning Methodology

### Consumption Prediction (Supervised)

Both electricity and water prediction use:
1. **Feature extraction**: time features (day, month, season, is_weekend), lag features (1-day, 7-day), rolling averages, occupancy, outdoor temperature, HVAC data
2. **Model comparison**: Linear Regression, Random Forest Regressor, Gradient Boosting Regressor
3. **Time-aware validation**: chronological 80/20 split (not random) to avoid data leakage
4. **Model selection**: best R² on held-out test set
5. **Evaluation**: MAE, RMSE, R²
6. **Forecasting**: features extrapolated from last 7 days' patterns

### Anomaly Detection (Unsupervised)

- **Algorithm**: Isolation Forest (scikit-learn)
- **Contamination**: 5% (configurable)
- **Features**: electricity, water, HVAC, peak demand, per-occupant ratios, rolling averages, occupancy, season
- **Severity**: classified by deviation from median (Low < 10%, Medium 10–25%, High 25–50%, Critical > 50%)
- **Output**: anomaly flag, score, severity, affected system, deviation %, explanation

### Efficiency Scoring

The Building Efficiency Index (0–100) is a **configurable weighted composite**:

| Category | Default Weight | Scoring Basis |
|---|---|---|
| Energy | 35% | kWh/person/day vs benchmark (5–25 kWh range) |
| Water | 20% | L/person/day vs benchmark (40–120 L range) |
| HVAC | 25% | HVAC share of electricity (35–60% range), after-hours penalty |
| Operational | 20% | Occupancy-consumption alignment, weekend usage, data completeness |

> ⚠️ This score is NOT an official industry certification (GRIHA, LEED, BEE, etc.). It is a data-driven relative assessment.

---

## Dataset Description

### Synthetic Demo Dataset

365 daily records covering January–December 2024.

**Generation includes:**
- Seasonal outdoor temperature variation (14–42°C, India-inspired)
- Monsoon humidity patterns
- Weekday/weekend occupancy profiles (2000 vs 400 persons)
- Temperature-driven HVAC consumption
- Gradual equipment degradation in the final 90 days
- ~5% artificially injected anomalies (electricity spikes, water spikes, zero readings)

### Dataset Schema

| Column | Type | Required | Description |
|---|---|---|---|
| `timestamp` | datetime | ✅ | Date of observation (YYYY-MM-DD) |
| `electricity_kwh` | float | ✅ | Daily electricity consumption (kWh) |
| `water_kl` | float | | Daily water consumption (kilolitres) |
| `hvac_kwh` | float | | HVAC energy consumption (kWh) |
| `hvac_hours` | float | | HVAC operating hours |
| `indoor_temp_c` | float | | Average indoor temperature (°C) |
| `outdoor_temp_c` | float | | Average outdoor temperature (°C) |
| `humidity_pct` | float | | Average humidity (%) |
| `occupancy` | integer | | Building occupancy (persons) |
| `operating_hours` | float | | Building operating hours |
| `equipment_load_kw` | float | | Equipment electrical load (kW) |
| `peak_demand_kva` | float | | Peak demand (kVA) |
| `electricity_tariff` | float | | Electricity tariff (₹/kWh) |
| `water_tariff` | float | | Water tariff (₹/KL) |

---

## Installation

### Prerequisites
- Python 3.11+
- pip

### Steps

```bash
# Clone or extract the project
cd toweriq

# Create a virtual environment (recommended)
python -m venv venv
venv\Scripts\activate   # Windows
# source venv/bin/activate  # Mac/Linux

# Install dependencies
pip install -r requirements.txt
```

---

## Running Locally

```bash
cd toweriq
streamlit run app.py
```

The app opens at **http://localhost:8501**

---

## Demo Mode

1. Open the app at `http://localhost:8501`
2. In the sidebar, select **"Demo (Synthetic)"**
3. Click **"▶ Load Demo Data"**
4. Click **"🔬 Run Full Analysis"**
5. Navigate through the pages using the sidebar navigation

The demo runs entirely offline using 365 days of pre-generated synthetic data.

---

## Uploading Real Data

1. Select **"Upload Data"** in the sidebar
2. Upload a CSV or Excel file matching the schema above
3. Click **"▶ Process Upload"**
4. Click **"🔬 Run Full Analysis"**

Download the sample template from the **Data Management** page for the correct format.

**Minimum requirements for ML training:** 60 rows with a `timestamp` and `electricity_kwh` column.

---

## Running Tests

```bash
cd toweriq

# Run all 64 tests
pytest tests/ -v

# Run specific test files
pytest tests/test_data_pipeline.py -v
pytest tests/test_ml_models.py -v
pytest tests/test_analytics.py -v
pytest tests/test_reporting.py -v
```

---

## Docker Instructions

### Build and run with Docker Compose

```bash
cd toweriq
docker-compose up --build
```

App available at **http://localhost:8501**

### Build and run manually

```bash
docker build -t toweriq:latest .
docker run -p 8501:8501 toweriq:latest
```

### Persistent storage

Docker Compose creates named volumes for `data/`, `models/`, and the SQLite database, so data persists across container restarts.

---

## Cloud Deployment

### ✅ Currently Deployed

**Live Application:** https://toweriq.streamlit.app/

The application is currently deployed on Streamlit Community Cloud and is publicly accessible.

### Option 1: Streamlit Community Cloud

1. Push the `toweriq/` folder to a public GitHub repository
2. Go to [share.streamlit.io](https://share.streamlit.io)
3. Connect your GitHub repository
4. Set the main file path to `app.py`
5. Click **Deploy**

> **Note:** Streamlit Community Cloud uses ephemeral storage. Uploaded files and the SQLite database will not persist across app restarts. For persistent storage, use Render or a cloud database.

### Option 2: Render (Docker)

1. Push the project to GitHub
2. Create a new **Web Service** on [render.com](https://render.com)
3. Select **Docker** as the environment
4. Set the port to `8501`
5. Add environment variable: `TOWERIQ_DB_PATH=/var/data/toweriq.db`
6. Mount a persistent disk at `/var/data`
7. Deploy

---

## Limitations

- **Efficiency scores are NOT official certifications.** They are data-driven relative assessments based on the available dataset.
- **Anomaly detection flags potential issues** — physical inspection is always required to confirm faults.
- **Financial savings are estimates**, not guarantees. They depend on implementation quality, occupant behaviour, and equipment condition.
- **Synthetic data** is generated from statistical patterns and does not represent any real building.
- **Daily granularity**: the demo dataset uses daily records. Hourly granularity would improve anomaly detection precision.
- **Sub-metering**: the platform analyses building-level consumption. Floor/zone/equipment-level analysis requires sub-meter data.
- **Free hosting** (Streamlit Cloud, Render free tier) has ephemeral storage — the SQLite database and uploaded files are lost on restart.

---

## Future Improvements

- Hourly data support for intra-day anomaly detection
- Sub-meter integration for floor/zone-level analysis
- BMS (Building Management System) API integration
- Multi-building portfolio view
- IoT sensor feed ingestion (MQTT, REST APIs)
- Comparative benchmarking against ECBC/BEE standards
- Carbon footprint calculation
- Automated report scheduling and email delivery
- Tenant-level energy attribution
- Interactive what-if savings simulator

---

*TowerIQ v1.0.0 — Yantrayuv Assignment*
