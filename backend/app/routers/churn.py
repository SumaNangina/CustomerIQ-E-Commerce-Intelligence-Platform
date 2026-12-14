import io
import pandas as pd
from fastapi import APIRouter, Depends, Query, HTTPException
from fastapi.responses import StreamingResponse
from sqlalchemy.orm import Session
from ..database import get_db
from ..services.analytics_store import store

router = APIRouter(prefix="/api/churn", tags=["Customer Churn Prediction"])


@router.get("")
def get_churn_prediction(
    inactivity_threshold: int = Query(default=90, ge=20, le=240),
    db: Session = Depends(get_db),
):
    store.ensure_loaded(db)
    try:
        res = store.get_churn(inactivity_threshold_days=inactivity_threshold)
        return {
            "is_demo": store.active_meta.get("is_demo", False),
            "methodology": res["methodology"],
            "config": res["config"],
            "risk_summary": res["risk_summary"],
            "models_comparison": res["models_comparison"],
            "roc_curves": res["roc_curves"],
            "pr_curves": res["pr_curves"],
            "shap_global_importance": res["shap_global_importance"],
            "at_risk_customers": res["at_risk_customers"],
        }
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc))


@router.get("/export")
def export_churn_csv(
    inactivity_threshold: int = Query(default=90, ge=20, le=240),
    db: Session = Depends(get_db),
):
    store.ensure_loaded(db)
    res = store.get_churn(inactivity_threshold_days=inactivity_threshold)
    rows = [
        {
            "customer_id": r["customer_id"],
            "country": r["country"],
            "recency_days": r["recency_days"],
            "frequency": r["frequency"],
            "monetary": r["monetary"],
            "aov": r["aov"],
            "avg_purchase_interval": r["avg_purchase_interval"],
            "churn_risk_probability": r["churn_risk_probability"],
            "risk_tier": r["risk_tier"],
            "top_shap_drivers": " | ".join(r["top_drivers"]),
        }
        for r in res["all_customer_risks"]
    ]
    df = pd.DataFrame(rows)
    buf = io.StringIO()
    df.to_csv(buf, index=False)
    buf.seek(0)
    return StreamingResponse(
        iter([buf.getvalue()]),
        media_type="text/csv",
        headers={"Content-Disposition": "attachment; filename=customeriq_churn_predictions.csv"},
    )
