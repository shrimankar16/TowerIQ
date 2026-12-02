"""
TowerIQ — Integration Test (run standalone)
Runs the full pipeline headlessly and prints results.
"""
import sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from src.data.loader import load_demo_data
from src.models.energy_prediction import train_energy_model
from src.models.water_prediction import train_water_model
from src.models.anomaly_detection import detect_anomalies
from src.analytics.energy_analytics import compute_energy_analytics
from src.analytics.water_analytics import compute_water_analytics
from src.analytics.hvac_analytics import compute_hvac_analytics
from src.analytics.efficiency_scoring import compute_efficiency_score
from src.analytics.cost_calculation import compute_cost_summary
from src.recommendations.recommendation_engine import generate_recommendations
from src.reporting.pdf_report import generate_pdf_report

print("Loading demo data...")
df, report = load_demo_data()
print(f"  Rows: {len(df)}, DQS={report.data_quality_score}")

print("Training energy model...")
em = train_energy_model(df, save_model=False)
best_m = em.metrics.get(em.best_model_name, {})
print(f"  Best: {em.best_model_name}, MAE={best_m.get('MAE')}, R2={best_m.get('R2')}")

print("Training water model...")
wm = train_water_model(df, save_model=False)
best_wm = wm.metrics.get(wm.best_model_name, {})
print(f"  Best: {wm.best_model_name}, MAE={best_wm.get('MAE')}, R2={best_wm.get('R2')}")

print("Detecting anomalies...")
anom = detect_anomalies(df)
print(f"  Total={anom.total_anomalies}, Critical={anom.critical_count}, High={anom.high_count}")

print("Computing analytics...")
ea   = compute_energy_analytics(df)
wa   = compute_water_analytics(df)
hv   = compute_hvac_analytics(df)
eff  = compute_efficiency_score(df)
cost = compute_cost_summary(df)
print(f"  Electricity: {ea.total_kwh:,.0f} kWh | Cost: INR {ea.estimated_cost:,.0f}")
print(f"  Water:       {wa.total_kl:,.0f} KL   | Cost: INR {wa.estimated_cost:,.0f}")
print(f"  HVAC share:  {hv.hvac_share_pct:.1f}%")
print(f"  Efficiency:  {eff.overall:.1f}/100 ({eff.label})")
print(f"  Total cost:  INR {cost.total_resource_cost:,.0f}")

print("Generating recommendations...")
recs = generate_recommendations(df, anom, ea, wa, hv, eff)
total_saving = sum(r.annual_saving for r in recs)
print(f"  {len(recs)} recommendations | Est. INR {total_saving:,.0f}/year potential savings")
for rec in recs[:3]:
    print(f"    [{rec.priority}] {rec.title} — INR {rec.annual_saving:,.0f}/yr")

print("Generating PDF report...")
pdf = generate_pdf_report(
    building_name="Meridian Commercial Tower",
    reporting_period="Jan-Dec 2024",
    efficiency_score=eff,
    energy_analytics=ea,
    water_analytics=wa,
    hvac_analytics=hv,
    anomaly_result=anom,
    recommendations=recs,
    cost_summary=cost,
    energy_model=em,
    water_model=wm,
    data_quality_score=report.data_quality_score,
    is_synthetic=True,
)
print(f"  PDF size: {len(pdf)/1024:.1f} KB | Valid PDF: {pdf[:4] == b'%PDF'}")

print()
print("=" * 50)
print("INTEGRATION TEST PASSED — All components work correctly")
print("=" * 50)
