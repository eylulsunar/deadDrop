import os
import sys
import tempfile
from pathlib import Path

import pytest
from cryptography.fernet import Fernet
from fastapi.testclient import TestClient

ROOT_DIR = Path(__file__).resolve().parent.parent
if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))

_TEST_DB_FILE = Path(tempfile.gettempdir()) / "deaddrop_pytest.db"
os.environ["DATABASE_URL"] = f"sqlite:///{_TEST_DB_FILE.as_posix()}"
os.environ["ENCRYPTION_KEY"] = Fernet.generate_key().decode("utf-8")


@pytest.fixture()
def db_session():
    from src.database import Base, SessionLocal, SystemStat, engine

    Base.metadata.drop_all(bind=engine)
    Base.metadata.create_all(bind=engine)
    session = SessionLocal()
    session.add(SystemStat(id=1, total_created=0, total_destroyed=0))
    session.commit()
    try:
        yield session
    finally:
        session.close()


@pytest.fixture()
def client(db_session):
    from src.main import app

    with TestClient(app) as test_client:
        yield test_client
