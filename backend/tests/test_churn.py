from app.ds_pipeline.ingestion import generate_demo_dataset
from app.ds_pipeline.cleaning import clean_transactions
from app.ds_pipeline.churn_engine import run_churn_prediction


def test_churn_pipeline_time_aware_and_shap():
    raw = generate_demo_dataset(seed=23, n_customers=150)
    cleaned, _ = clean_transactions(raw)
    res = run_churn_prediction(cleaned, inactivity_threshold_days=90)

    assert len(res["models_comparison"]) == 3
    model_names = {m["model"] for m in res["models_comparison"]}
    assert model_names == {"Logistic Regression", "Random Forest", "XGBoost"}

    for m in res["models_comparison"]:
        assert 0.0 <= m["roc_auc"] <= 1.0
        assert 0.0 <= m["pr_auc"] <= 1.0
        assert 0.0 <= m["f1_score"] <= 1.0

    assert len(res["shap_global_importance"]) > 0
    assert res["shap_global_importance"][0]["mean_abs_shap"] > 0

    for cust in res["at_risk_customers"]:
        assert 0.0 <= cust["churn_risk_probability"] <= 1.0
        assert len(cust["top_drivers"]) == 3
