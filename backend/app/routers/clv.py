import io
import pandas as pd
from fastapi import APIRouter, Depends, Query, HTTPException
from fastapi.responses import StreamingResponse
from sqlalchemy.orm import Session
from ..database import get_db
from ..services.analytics_store import store

router = APIRouter(prefix="/api/clv", tags=["Customer Lifetime Value"])


@router.get("")
def get_clv_analysis(
    horizon_months: int = Query(default=12, ge=3, le=36),
    db: Session = Depends(get_db),
):
    store.ensure_loaded(db)
    try:
        res = store.get_clv(horizon_months=horizon_months)
        return {
            "is_demo": store.active_meta.get("is_demo", False),
            "methodology": res["methodology"],
            "horizon_months": res["horizon_months"],
            "summary": res["summary"],
            "distribution": res["distribution"],
            "clv_by_segment": res["clv_by_segment"],
            "pareto_concentration": res["pareto_concentration"],
            "top_customers": res["top_customers"],
        }
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc))


@router.get("/export")
def export_clv_csv(
    horizon_months: int = Query(default=12, ge=3, le=36),
    db: Session = Depends(get_db),
):
    store.ensure_loaded(db)
    res = store.get_clv(horizon_months=horizon_months)
    df = res["customers_df"][[
        "CustomerID", "country", "segment", "frequency", "aov",
        "lifespan_days", "recency_days", "p_alive", "monthly_purchase_rate",
        "historical_clv", "predicted_clv_12m", "total_estimated_clv"
    ]].sort_values("total_estimated_clv", ascending=False)
    buf = io.StringIO()
    df.to_csv(buf, index=False)
    buf.seek(0)
    return StreamingResponse(
        iter([buf.getvalue()]),
        media_type="text/csv",
        headers={"Content-Disposition": "attachment; filename=customeriq_clv_estimates.csv"},
    )
