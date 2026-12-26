import logging
from contextlib import asynccontextmanager
from datetime import datetime, timedelta, timezone
from pathlib import Path
from threading import Event, Thread
from typing import Optional

from fastapi import Depends, FastAPI, HTTPException, Request, status
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field
from sqlalchemy import delete, text, update
from sqlalchemy.orm import Session

from src.crypto import (
    decrypt_text,
    encrypt_text,
    hash_passphrase,
    verify_passphrase,
)
from src.database import (
    AccessLog,
    SecretNote,
    SessionLocal,
    SystemStat,
    get_db,
    init_db,
    utc_now,
)


@asynccontextmanager
async def lifespan(app: FastAPI):
    init_db()
    _cleanup_expired()
    stop = Event()
    worker = Thread(target=_cleanup_loop, args=(stop,), daemon=True)
    worker.start()
    try:
        yield
    finally:
        stop.set()
        worker.join()


app = FastAPI(title="DeadDrop API", version="1.0.0", lifespan=lifespan)

STATIC_DIR = Path(__file__).resolve().parent / "static"
app.mount("/static", StaticFiles(directory=str(STATIC_DIR)), name="static")

DB_DEPENDENCY = Depends(get_db)


@app.get("/", include_in_schema=False)
def index_page():
    return FileResponse(STATIC_DIR / "index.html")


@app.get("/s/{secret_id}", include_in_schema=False)
def reveal_page(secret_id: str):
    return FileResponse(STATIC_DIR / "reveal.html")


class SecretCreateRequest(BaseModel):
    content: str = Field(..., min_length=1, max_length=10_000)
    max_views: int = Field(default=1, ge=1, le=20)
    ttl_minutes: int = Field(default=60, ge=1, le=10_080)
    passphrase: Optional[str] = Field(default=None, max_length=128)  # noqa: UP045


class SecretRevealRequest(BaseModel):
    passphrase: Optional[str] = None  # noqa: UP045


def _ensure_utc(dt: datetime) -> datetime:
    if dt.tzinfo is not None:
        return dt
    return dt.replace(tzinfo=timezone.utc)  # noqa: UP017


def _log_access(
    db: Session, secret_id: Optional[str], action: str, status_code: int  # noqa: UP045
) -> None:
    db.add(AccessLog(secret_id=secret_id, action=action, status_code=status_code))


def _increment_stat(db: Session, created: int = 0, destroyed: int = 0) -> None:
    db.execute(
        update(SystemStat).where(SystemStat.id == 1).values(
            total_created=SystemStat.total_created + created,
            total_destroyed=SystemStat.total_destroyed + destroyed,
        )
    )


def _cleanup_expired() -> None:
    with SessionLocal.begin() as db:
        result = db.execute(delete(SecretNote).where(SecretNote.expires_at <= utc_now()))
        if result.rowcount:
            _increment_stat(db, destroyed=result.rowcount)


def _cleanup_loop(stop: Event) -> None:
    while not stop.wait(60):
        try:
            _cleanup_expired()
        except Exception:
            logging.getLogger(__name__).exception("Süresi dolan notlar temizlenemedi.")


@app.get("/health")
def health_check(db: Session = DB_DEPENDENCY):
    db.execute(text("SELECT 1"))
    return {
        "status": "ok",
        "service": "deaddrop",
        "timestamp": utc_now().isoformat(),
    }


@app.get("/api/stats")
def get_stats(db: Session = DB_DEPENDENCY):
    stat = db.get(SystemStat, 1)
    return {
        "total_created": stat.total_created if stat else 0,
        "total_destroyed": stat.total_destroyed if stat else 0,
    }


@app.post("/api/secrets", status_code=status.HTTP_201_CREATED)
def create_secret(
    payload: SecretCreateRequest,
    request: Request,
    db: Session = DB_DEPENDENCY,
):
    now = utc_now()
    pass_hash = (
        hash_passphrase(payload.passphrase) if payload.passphrase else None
    )
    note = SecretNote(
        encrypted_content=encrypt_text(payload.content),
        passphrase_hash=pass_hash,
        remaining_views=payload.max_views,
        expires_at=now + timedelta(minutes=payload.ttl_minutes),
    )
    db.add(note)
    db.flush()
    _increment_stat(db, created=1)
    _log_access(db, note.id, "create", status.HTTP_201_CREATED)
    db.commit()

    base_url = str(request.base_url).rstrip("/")
    return {
        "id": note.id,
        "share_url": f"{base_url}/s/{note.id}",
        "remaining_views": note.remaining_views,
        "expires_at": _ensure_utc(note.expires_at).isoformat(),
        "requires_passphrase": note.passphrase_hash is not None,
    }


@app.get("/api/secrets/{secret_id}/status")
def secret_status(secret_id: str, db: Session = DB_DEPENDENCY):
    note = db.get(SecretNote, secret_id)
    if note is None:
        raise HTTPException(
            status_code=status.HTTP_410_GONE,
            detail="Bu not bulunamadı veya daha önce imha edildi.",
        )

    if _ensure_utc(note.expires_at) <= utc_now():
        result = db.execute(delete(SecretNote).where(SecretNote.id == secret_id))
        if result.rowcount:
            _increment_stat(db, destroyed=1)
        _log_access(db, None, "expired", status.HTTP_410_GONE)
        db.commit()
        raise HTTPException(
            status_code=status.HTTP_410_GONE,
            detail="Bu notun süresi doldu ve kalıcı olarak imha edildi.",
        )

    return {
        "id": note.id,
        "available": True,
        "remaining_views": note.remaining_views,
        "expires_at": _ensure_utc(note.expires_at).isoformat(),
        "requires_passphrase": note.passphrase_hash is not None,
    }


@app.post("/api/secrets/{secret_id}/reveal")
def reveal_secret(
    secret_id: str,
    payload: Optional[SecretRevealRequest] = None,  # noqa: UP045
    db: Session = DB_DEPENDENCY,
):
    query = db.query(SecretNote).filter(SecretNote.id == secret_id)
    dialect = db.get_bind().dialect.name
    if dialect == "sqlite":
        # Reserve the write lock before reading the remaining view count.
        db.execute(text("BEGIN IMMEDIATE"))
    elif dialect == "postgresql":
        query = query.with_for_update()

    note = query.first()
    if note is None:
        _log_access(db, None, "reveal_gone", status.HTTP_410_GONE)
        db.commit()
        raise HTTPException(
            status_code=status.HTTP_410_GONE,
            detail="Bu not daha önce okunup imha edildi veya hiç var olmadı.",
        )

    if _ensure_utc(note.expires_at) <= utc_now():
        db.delete(note)
        _increment_stat(db, destroyed=1)
        _log_access(db, None, "reveal_expired", status.HTTP_410_GONE)
        db.commit()
        raise HTTPException(
            status_code=status.HTTP_410_GONE,
            detail="Bu notun süresi doldu ve imha edildi.",
        )

    given_passphrase = payload.passphrase if payload else None
    if note.passphrase_hash is not None:
        valid = bool(
            given_passphrase
            and verify_passphrase(given_passphrase, note.passphrase_hash)
        )
        if not valid:
            _log_access(db, note.id, "reveal_forbidden", status.HTTP_403_FORBIDDEN)
            db.commit()
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Erişim parolası hatalı veya eksik.",
            )

    plain_content = decrypt_text(note.encrypted_content)
    note.remaining_views -= 1
    destroyed = note.remaining_views <= 0

    if destroyed:
        db.delete(note)
        _increment_stat(db, destroyed=1)
        _log_access(db, None, "reveal_and_destroy", status.HTTP_200_OK)
    else:
        _log_access(db, note.id, "reveal", status.HTTP_200_OK)

    remaining_views = note.remaining_views
    db.commit()
    return {
        "content": plain_content,
        "remaining_views": remaining_views,
        "destroyed": destroyed,
    }
