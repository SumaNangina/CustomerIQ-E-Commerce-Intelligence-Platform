from fastapi import APIRouter, Depends
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session
from ..database import get_db
from ..services.analytics_store import store
from ..ds_pipeline.ai_engine import build_grounded_context, answer_analytics_question
from .overview import compute_overview_data

router = APIRouter(prefix="/api/ai", tags=["AI Business Intelligence Assistant"])


class AiQuestionRequest(BaseModel):
    question: str = Field(..., min_length=3, max_length=1000)


def _assemble_context():
    overview = compute_overview_data()
    rfm = store.get_rfm()
    cohorts = store.get_cohorts()
    clv = store.get_clv()
    churn = store.get_churn()
    stats = store.get_stats()
    return build_grounded_context(
        dataset_meta=store.active_meta,
        overview=overview,
        rfm=rfm,
        cohorts=cohorts,
        clv=clv,
        churn=churn,
        stats=stats,
    )


@router.post("/ask")
def ask_bi_assistant(payload: AiQuestionRequest, db: Session = Depends(get_db)):
    store.ensure_loaded(db)
    ctx = _assemble_context()
    response = answer_analytics_question(payload.question, ctx)
    return response


@router.get("/briefing")
def get_automated_briefings(db: Session = Depends(get_db)):
    store.ensure_loaded(db)
    ctx = _assemble_context()
    return {
        "is_demo": store.active_meta.get("is_demo", False),
        "executive_summary": answer_analytics_question("Summarize this month's executive performance.", ctx),
        "segment_insights": answer_analytics_question("Which customer segment generates the highest revenue?", ctx),
        "retention_recommendations": answer_analytics_question("What are the biggest customer retention problems?", ctx),
        "churn_report": answer_analytics_question("Why are customers becoming inactive and what should we do to retain high-value customers?", ctx),
        "context_snapshot": ctx,
    }
