from contextlib import asynccontextmanager
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from .config import settings
from .database import Base, engine, SessionLocal
from .services.analytics_store import store
from .routers import data, overview, rfm, cohorts, clv, churn, stats, ai_assistant, reports


@asynccontextmanager
async def lifespan(app: FastAPI):
    Base.metadata.create_all(bind=engine)
    db = SessionLocal()
    try:
        store.ensure_loaded(db)
    finally:
        db.close()
    yield


app = FastAPI(
    title=settings.APP_NAME,
    version=settings.APP_VERSION,
    description="AI-Powered E-commerce Customer Intelligence & Behaviour Analytics API",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins_list + ["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(data.router)
app.include_router(overview.router)
app.include_router(rfm.router)
app.include_router(cohorts.router)
app.include_router(clv.router)
app.include_router(churn.router)
app.include_router(stats.router)
app.include_router(ai_assistant.router)
app.include_router(reports.router)


@app.get("/api/health")
def health_check():
    return {
        "status": "healthy",
        "app": settings.APP_NAME,
        "version": settings.APP_VERSION,
        "dataset_loaded": not store.cleaned_df.empty,
    }
