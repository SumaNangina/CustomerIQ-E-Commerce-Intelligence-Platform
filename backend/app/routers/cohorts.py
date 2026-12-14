import io
import pandas as pd
from fastapi import APIRouter, Depends, HTTPException
from fastapi.responses import StreamingResponse
from sqlalchemy.orm import Session
from ..database import get_db
from ..services.analytics_store import store

router = APIRouter(prefix="/api/cohorts", tags=["Cohort & Retention Analysis"])


@router.get("")
def get_cohort_analysis(db: Session = Depends(get_db)):
    store.ensure_loaded(db)
    try:
        res = store.get_cohorts()
        return {"is_demo": store.active_meta.get("is_demo", False), **res}
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc))


@router.get("/export")
def export_cohorts_csv(db: Session = Depends(get_db)):
    store.ensure_loaded(db)
    res = store.get_cohorts()
    rows = []
    for item in res["heatmap"]:
        row = {
            "Cohort": item["cohort"],
            "CohortSize": item["cohort_size"],
            "RepeatPurchaseRatePct": item["repeat_purchase_rate_pct"],
        }
        row.update(item["retention"])
        rows.append(row)
    df = pd.DataFrame(rows)
    buf = io.StringIO()
    df.to_csv(buf, index=False)
    buf.seek(0)
    return StreamingResponse(
        iter([buf.getvalue()]),
        media_type="text/csv",
        headers={"Content-Disposition": "attachment; filename=customeriq_cohort_retention.csv"},
    )
