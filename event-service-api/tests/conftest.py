
import sys
import os
import pytest
from pathlib import Path
from sqlalchemy import create_engine, text, select, func, event
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool
from fastapi.testclient import TestClient

REPO_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO_ROOT))

@pytest.fixture(scope="session", autouse=True)
def configure_test_environment():
    original_env = {k: os.environ.get(k) for k in [
        "RL_DEFAULT", "RL_CHECK",
        "POSTGRES_USER", "POSTGRES_PASSWORD", "POSTGRES_DB",
        "POSTGRES_HOST", "POSTGRES_PORT",
        "PGBOUNCER_USER", "PGBOUNCER_PASSWORD", "PGBOUNCER_HOST", "PGBOUNCER_PORT",
    ]}

    os.environ.setdefault("RL_DEFAULT", "250/second")
    os.environ.setdefault("RL_CHECK",   "250/second")
    os.environ.setdefault("POSTGRES_USER", "postgres")
    os.environ.setdefault("POSTGRES_PASSWORD", "test")
    os.environ.setdefault("POSTGRES_DB", "sim_swap_test")
    os.environ.setdefault("POSTGRES_HOST", "localhost")
    os.environ.setdefault("POSTGRES_PORT", "5432")
    os.environ.setdefault("PGBOUNCER_USER", "postgres")
    os.environ.setdefault("PGBOUNCER_PASSWORD", "test")
    os.environ.setdefault("PGBOUNCER_HOST", "localhost")
    os.environ.setdefault("PGBOUNCER_PORT", "5432")

    yield

    for key, value in original_env.items():
        if value is None:
            os.environ.pop(key, None)
        else:
            os.environ[key] = value

@pytest.fixture(scope="session", autouse=True)
def sqlite_memory_bindings():
    """
    Create a single in-memory SQLite engine and rebind:
      - app.config.engine / SessionLocal  (normal queries)
      - app.config.ddl_engine / DDLSessionLocal (DDL operations)
    All to the same SQLite engine. Also add a test-only PK shim for BigInteger.
    """
    import app.config as config_module
    import app.models as models_module  

    sqlite_engine = create_engine(
        "sqlite+pysqlite:///:memory:",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
        future=True,
    )
    TestSessionLocal = sessionmaker(
        bind=sqlite_engine, autocommit=False, autoflush=False, future=True
    )

    patcher = pytest.MonkeyPatch()
    patcher.setattr(config_module, "engine", sqlite_engine, raising=False)
    patcher.setattr(config_module, "SessionLocal", TestSessionLocal, raising=False)
    patcher.setattr(config_module, "ddl_engine", sqlite_engine, raising=False)
    patcher.setattr(config_module, "DDLSessionLocal", TestSessionLocal, raising=False)

    models_module.Base.metadata.create_all(sqlite_engine)
    try:
        from app.models import SimEvent
    except Exception:
        SimEvent = None

    if SimEvent is not None:
        @event.listens_for(TestSessionLocal, "before_flush")
        def _assign_sim_event_pk(session, _flush_ctx, _instances):
            for obj in session.new:
                if isinstance(obj, SimEvent) and getattr(obj, "event_id", None) is None:
                    current_max = session.execute(select(func.max(SimEvent.event_id))).scalar() or 0
                    obj.event_id = current_max + 1

    try:
        yield sqlite_engine, TestSessionLocal
    finally:
        models_module.Base.metadata.drop_all(sqlite_engine)
        patcher.undo()

@pytest.fixture(autouse=True)
def reset_db_between_tests(sqlite_memory_bindings):
    sqlite_engine, _ = sqlite_memory_bindings
    with sqlite_engine.begin() as conn:
        try:
            conn.execute(text("DELETE FROM sim_events"))
        except Exception:
            pass
    yield

@pytest.fixture(scope="function")
def db_session(sqlite_memory_bindings):
    _, TestSessionLocal = sqlite_memory_bindings
    session = TestSessionLocal()
    try:
        yield session
        session.commit()
    finally:
        session.close()

@pytest.fixture(scope="session")
def client(configure_test_environment, sqlite_memory_bindings):
  
    patcher = pytest.MonkeyPatch()
    import app.routers.sim_events as sim_events_api
    patcher.setattr(sim_events_api, "daily_partition_task", lambda: None, raising=False)
    patcher.setattr(sim_events_api, "precreate_partitions", lambda _db: None, raising=False)

    import importlib, app.main as app_module
    app_module = importlib.reload(app_module)

    with TestClient(app_module.app) as http_client:
        try:
            yield http_client
        finally:
            patcher.undo()
