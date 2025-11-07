import sys
import os
import pytest
from fastapi.testclient import TestClient
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

import app.database.database as db_mod
import app.database.models as models


@pytest.fixture(scope="session", autouse=True)
def test_env_session():
    orig = {k: os.environ.get(k) for k in [
        "RL_DEFAULT", "RL_CHECK",
        "POSTGRES_USER", "POSTGRES_PASSWORD", "POSTGRES_DB",
        "POSTGRES_HOST", "POSTGRES_PORT",
    ]}

    os.environ["RL_DEFAULT"] = os.environ.get("RL_DEFAULT", "250/second")
    os.environ["RL_CHECK"]   = os.environ.get("RL_CHECK",   "250/second")

    yield

    for k, v in orig.items():
        if v is None:
            os.environ.pop(k, None)
        else:
            os.environ[k] = v


@pytest.fixture(scope="session", autouse=True)
def sqlite_engine_and_bind():
    engine = create_engine(
        "sqlite+pysqlite:///:memory:",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
        future=True,
    )
    TestingSessionLocal = sessionmaker(bind=engine, autocommit=False, autoflush=False, future=True)

    db_mod.engine = engine
    db_mod.SessionLocal = TestingSessionLocal

    models.Base.metadata.create_all(engine)
    yield


@pytest.fixture(scope="session")
def client(test_env_session, sqlite_engine_and_bind):
    import app.main as main_mod
    return TestClient(main_mod.app)

@pytest.fixture(scope="function")
def db_session():
    session = db_mod.SessionLocal()
    try:
        yield session
        session.commit()
    finally:
        session.close()
