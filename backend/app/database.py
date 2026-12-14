from sqlalchemy import create_engine, text
from sqlalchemy.orm import sessionmaker, declarative_base
from .config import settings
import logging

logger = logging.getLogger(__name__)

Base = declarative_base()


def _create_db_engine():
    try:
        engine = create_engine(settings.DATABASE_URL, pool_pre_ping=True)
        with engine.connect() as conn:
            conn.execute(text("SELECT 1"))
        logger.info("Connected to PostgreSQL database.")
        return engine
    except Exception as exc:
        if settings.USE_SQLITE_FALLBACK:
            logger.warning(f"PostgreSQL unavailable ({exc}); falling back to SQLite at {settings.SQLITE_URL}.")
            return create_engine(settings.SQLITE_URL, connect_args={"check_same_thread": False})
        raise


engine = _create_db_engine()
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)


def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()
