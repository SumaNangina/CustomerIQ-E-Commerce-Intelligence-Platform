import io
import pandas as pd
from fastapi import APIRouter, Depends, Query, HTTPException
from fastapi.responses import StreamingResponse
from sqlalchemy.orm import Session
from typing import Optional
from ..database import get_db
from ..services.analytics_store import store

router = APIRouter(prefix="/api/rfm", tags=["RFM Segmentation"])


@router.get("")
def get_rfm_analysis(
    n_clusters: Optional[int] = Query(default=None, ge=2, le=8),
    db: Session = Depends(get_db),
):
    store.ensure_loaded(db)
    try:
        res = store.get_rfm(n_clusters=n_clusters)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc))

    return {
        "is_demo": store.active_meta.get("is_demo", False),
        "chosen_k": res["chosen_k"],
        "recommended_k": res["recommended_k"],
        "silhouette_score": res["silhouette_score"],
        "methodology": res["methodology"],
        "global_medians": res["global_medians"],
        "elbow_curve": res["elbow_curve"],
        "segments": res["segments"],
        "scatter_points": res["scatter_points"],
        "customer_records": res["customer_records"][:150],
    }


@router.get("/export")
def export_rfm_csv(
    n_clusters: Optional[int] = Query(default=None, ge=2, le=8),
    db: Session = Depends(get_db),
):
    store.ensure_loaded(db)
    res = store.get_rfm(n_clusters=n_clusters)
    export_df = pd.DataFrame(res["customer_records"])
    buf = io.StringIO()
    export_df.to_csv(buf, index=False)
    buf.seek(0)
    return StreamingResponse(
        iter([buf.getvalue()]),
        media_type="text/csv",
        headers={"Content-Disposition": "attachment; filename=customeriq_rfm_segmentation.csv"},
    )
