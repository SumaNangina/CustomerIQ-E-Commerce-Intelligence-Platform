from app.ds_pipeline.ingestion import generate_demo_dataset
from app.ds_pipeline.cleaning import clean_transactions
from app.ds_pipeline.rfm_engine import compute_rfm_analysis
from app.ds_pipeline.clv_engine import compute_clv_analysis


def test_clv_historical_vs_predicted():
    raw = generate_demo_dataset(seed=19, n_customers=100)
    cleaned, _ = clean_transactions(raw)
    rfm = compute_rfm_analysis(cleaned, n_clusters=4)
    clv = compute_clv_analysis(cleaned, rfm_customers_df=rfm["customers_df"], horizon_months=12)

    df = clv["customers_df"]
    assert (df["p_alive"] >= 0.0).all() and (df["p_alive"] <= 1.0).all()
    assert (df["predicted_clv_12m"] >= 0.0).all()
    assert (df["total_estimated_clv"] >= df["historical_clv"]).all()
    assert 0.0 <= clv["summary"]["top_20_pct_historical_share"] <= 100.0
    assert len(clv["pareto_concentration"]) == 10
