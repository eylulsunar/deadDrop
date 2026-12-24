import uuid
from datetime import datetime, timezone

from sqlalchemy import (
    Column,
    DateTime,
    ForeignKey,
    Integer,
    String,
    Text,
    create_engine,
)
from sqlalchemy.orm import declarative_base, sessionmaker

from src.config import DATABASE_URL

connect_args = (
    {"check_same_thread": False} if DATABASE_URL.startswith("sqlite") else {}
)
engine = create_engine(
    DATABASE_URL, connect_args=connect_args, pool_pre_ping=True
)
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
Base = declarative_base()


def utc_now() -> datetime:
    return datetime.now(timezone.utc)  # noqa: UP017



class SecretNote(Base):
    __tablename__ = "secrets"

    id = Column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    encrypted_content = Column(Text, nullable=False)
    passphrase_hash = Column(String(128), nullable=True)
    remaining_views = Column(Integer, nullable=False, default=1)
    expires_at = Column(DateTime(timezone=True), nullable=False)
    created_at = Column(DateTime(timezone=True), nullable=False, default=utc_now)


class AccessLog(Base):
    __tablename__ = "access_logs"

    id = Column(Integer, primary_key=True, autoincrement=True)
    secret_id = Column(
        String(36),
        ForeignKey("secrets.id", ondelete="SET NULL"),
        nullable=True,
    )
    action = Column(String(32), nullable=False)
    status_code = Column(Integer, nullable=False)
    accessed_at = Column(DateTime(timezone=True), nullable=False, default=utc_now)


class SystemStat(Base):
    __tablename__ = "system_stats"

    id = Column(Integer, primary_key=True, default=1)
    total_created = Column(Integer, nullable=False, default=0)
    total_destroyed = Column(Integer, nullable=False, default=0)


def init_db() -> None:
    Base.metadata.create_all(bind=engine)
    with SessionLocal() as db:
        if db.get(SystemStat, 1) is None:
            db.add(SystemStat(id=1, total_created=0, total_destroyed=0))
            db.commit()


def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()
