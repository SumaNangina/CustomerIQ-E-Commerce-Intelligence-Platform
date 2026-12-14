from app.ds_pipeline.ingestion import generate_demo_dataset
from app.ds_pipeline.cleaning import clean_transactions
from app.ds_pipeline.rfm_engine import compute_rfm_analysis


def test_rfm_clustering_and_segments():
    raw = generate_demo_dataset(seed=7, n_customers=120)
    cleaned, _ = clean_transactions(raw)
    res = compute_rfm_analysis(cleaned, n_clusters=5)

    assert res["chosen_k"] == 5
    assert -1.0 <= res["silhouette_score"] <= 1.0
    assert len(res["segments"]) == 5
    assert len(res["elbow_curve"]) >= 4

    total_share = sum(s["revenue_share_pct"] for s in res["segments"])
    assert 99.5 <= total_share <= 100.5

    # Ensure every segment has non-empty rationale derived from centroids
    for seg in res["segments"]:
        assert seg["customer_count"] > 0
        assert len(seg["rationale"]) > 15
