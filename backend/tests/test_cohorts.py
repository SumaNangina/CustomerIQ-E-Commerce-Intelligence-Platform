from app.ds_pipeline.ingestion import generate_demo_dataset
from app.ds_pipeline.cleaning import clean_transactions
from app.ds_pipeline.cohort_engine import compute_cohort_analysis


def test_cohort_retention_matrix():
    raw = generate_demo_dataset(seed=11, n_customers=100)
    cleaned, _ = clean_transactions(raw)
    res = compute_cohort_analysis(cleaned)

    assert res["total_cohorts"] >= 3
    assert 0.0 <= res["overall_repeat_purchase_rate_pct"] <= 100.0
    for row in res["heatmap"]:
        assert row["retention"]["M0"] == 100.0
        for val in row["retention"].values():
            if val is not None:
                assert 0.0 <= val <= 100.0
