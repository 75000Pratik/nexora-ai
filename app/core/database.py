from sqlalchemy import create_engine
from sqlalchemy.orm import DeclarativeBase, sessionmaker

from app.core.config import settings


engine_options = {
    "pool_pre_ping": True,
}

if settings.database_url.startswith(("postgresql://", "postgresql+")):
    engine_options.update(
        pool_timeout=10,
        connect_args={"connect_timeout": 5},
    )

engine = create_engine(
    settings.database_url,
    **engine_options,
)

SessionLocal = sessionmaker(
    bind=engine,
    autoflush=False,
    autocommit=False,
)


class Base(DeclarativeBase):
    pass


def get_db():
    db = SessionLocal()

    try:
        yield db
    finally:
        db.close()
