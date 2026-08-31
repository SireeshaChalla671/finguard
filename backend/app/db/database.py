from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker, DeclarativeBase
from app.config import settings

# Create engine with lazy connection initialization
engine = create_engine(
    settings.DATABASE_URL,
    pool_pre_ping=True,
    echo=False
)

SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)


class Base(DeclarativeBase):
    """Base model class for SQLAlchemy models."""
    pass


def init_db(bind_engine=None):
    """Explicit database initialization helper to create schema tables."""
    target_engine = bind_engine or engine
    Base.metadata.create_all(bind=target_engine)


def get_db():
    """Dependency for providing database session."""
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()
