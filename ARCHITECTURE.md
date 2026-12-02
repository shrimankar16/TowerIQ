# TowerIQ — Technical Architecture Document

## 1. System Overview

TowerIQ is a multi-tier web application built on Python 3.11+. It follows a modular pipeline architecture separating data ingestion, ML processing, analytics computation, and UI presentation.

```
┌─────────────────────────────────────────────────────────────────┐
│                        STREAMLIT UI LAYER                       │
│  app.py  |  pages/1–8  |  Plotly charts  |  HTML/CSS           │
└─────────────────────────┬───────────────────────────────────────┘
                          │
┌─────────────────────────▼───────────────────────────────────────┐
│                    ANALYTICS & ML LAYER                         │
│  energy_analytics │ water_analytics │ hvac_analytics           │
│  efficiency_scoring │ cost_calculation │ recommendation_engine │
│  energy_prediction │ water_prediction │ anomaly_detection       │
└─────────────────────────┬───────────────────────────────────────┘
                          │
┌─────────────────────────▼───────────────────────────────────────┐
│                    DATA PIPELINE LAYER                          │
│  synthetic_data │ loader │ validation │ preprocessing           │
│  feature_engineering                                            │
└─────────────────────────┬───────────────────────────────────────┘
                          │
┌─────────────────────────▼───────────────────────────────────────┐
│                    PERSISTENCE LAYER                            │
│  SQLite + SQLAlchemy ORM │ Pickle model files │ CSV/Excel files │
└─────────────────────────────────────────────────────────────────┘
```

## 2. Data Flow

```
User Action (Load Demo / Upload File)
        │
        ▼
   loader.py ──► validation.py ──► apply_cleaning()
        │
        ▼
   preprocessing.py (time features, imputation, derived cols)
        │
        ▼
   feature_engineering.py (ML feature matrices)
        │
   ┌────┴────┐
   ▼         ▼
energy_   water_
prediction  prediction
(RF/GB/LR) (RF/GB/LR)
   │         │
   └────┬────┘
        │
        ▼
  anomaly_detection.py (Isolation Forest)
        │
        ▼
  energy/water/hvac_analytics.py (KPIs, trends)
        │
        ▼
  efficiency_scoring.py (0–100 BEI)
        │
        ▼
  cost_calculation.py (₹ estimates)
        │
        ▼
  recommendation_engine.py (ranked recommendations)
        │
        ▼
  UI pages + PDF/Excel/CSV export
```

## 3. ML Architecture

### Electricity Prediction
- **Algorithm**: Random Forest Regressor (default best), Gradient Boosting, Linear Regression
- **Features (up to 18)**: day_of_week, month, is_weekend, season_code, day_of_year, week_of_year, outdoor_temp_c, indoor_temp_c, humidity_pct, occupancy, operating_hours, equipment_load_kw, hvac_kwh, cdd, hdd, elec_lag1, elec_lag7, elec_7d_avg
- **Validation**: Chronological 80/20 split
- **Hyperparameters**: n_estimators=100, random_state=42

### Water Prediction
- **Algorithm**: Same model family as electricity
- **Features (up to 11)**: day_of_week, month, is_weekend, season_code, day_of_year, occupancy, operating_hours, outdoor_temp_c, humidity_pct, water_lag1, water_7d_avg

### Anomaly Detection
- **Algorithm**: Isolation Forest
- **Contamination**: 5% (configurable via config.py)
- **Features (up to 17)**: all consumption columns, occupancy, temperature, humidity, derived ratios
- **Severity**: deviation from median — Low (<10%), Medium (10–25%), High (25–50%), Critical (>50%)

## 4. Database Schema (SQLite)

```sql
datasets        (id, name, source, rows, columns, date_min, date_max, file_hash, data_quality, is_active, created_at)
anomalies       (id, dataset_id, timestamp, system, severity, deviation_pct, observed_value, expected_value, explanation, detected_at)
efficiency_scores (id, dataset_id, overall_score, energy_score, water_score, hvac_score, operational_score, label, created_at)
reports         (id, dataset_id, report_type, generated_at, summary)
recommendations (id, dataset_id, rec_id, title, category, priority, annual_saving, generated_at)
```

## 5. Configuration Points

All tuneable parameters live in `src/utils/config.py`:
- Efficiency score weights
- Anomaly contamination rate
- Anomaly severity thresholds
- Min training rows
- Default tariffs
- Score bands and labels
- Recommendation categories and time horizons

## 6. Technology Decisions

| Component | Technology | Rationale |
|---|---|---|
| Web framework | Streamlit | Rapid ML app development; no frontend expertise needed |
| ML | Scikit-learn | Production-quality, well-documented, no paid APIs |
| Visualisation | Plotly | Interactive, professional-grade charts |
| Database | SQLite + SQLAlchemy | Zero-config, file-based, portable |
| PDF | ReportLab | Pure Python, no external services |
| Containerisation | Docker | Portable, reproducible deployment |

## 7. Security Considerations

- File uploads validated for type (CSV/Excel only) and size (50 MB limit)
- No secrets or API keys in code — environment variables via `.env`
- SQLite queries use SQLAlchemy ORM (parameterised — no SQL injection risk)
- No external API calls; fully offline capable
- Non-root Docker user for container security
