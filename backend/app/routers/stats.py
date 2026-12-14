from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from ..database import get_db
from ..services.analytics_store import store

router = APIRouter(prefix="/api/stats", tags=["Statistical Analysis"])


@router.get("")
def get_statistical_analysis(db: Session = Depends(get_db)):
    store.ensure_loaded(db)
    try:
        res = store.get_stats()
        return {"is_demo": store.active_meta.get("is_demo", False), **res}
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc))
