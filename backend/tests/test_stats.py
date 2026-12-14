from app.ds_pipeline.ingestion import generate_demo_dataset
from app.ds_pipeline.cleaning import clean_transactions
from app.ds_pipeline.rfm_engine import compute_rfm_analysis
from app.ds_pipeline.cohort_engine import compute_cohort_analysis
from app.ds_pipeline.stats_engine import compute_statistical_analysis


def test_statistical_hypothesis_tests():
    raw = generate_demo_dataset(seed=31, n_customers=150)
    cleaned, _ = clean_transactions(raw)
    rfm = compute_rfm_analysis(cleaned, n_clusters=4)
    cohorts = compute_cohort_analysis(cleaned)
    stats = compute_statistical_analysis(cleaned, rfm_customers_df=rfm["customers_df"], cohort_result=cohorts)

    assert len(stats["hypothesis_tests"]) >= 4
    for ht in stats["hypothesis_tests"]:
        assert 0.0 <= ht["p_value"] <= 1.0
        assert len(ht["assumptions"]) > 10
        assert len(ht["interpretation"]) > 15

    assert len(stats["distributions"]) == 4
    for d in stats["distributions"]:
        assert d["ci_95_mean"][0] <= d["ci_95_mean"][1]
