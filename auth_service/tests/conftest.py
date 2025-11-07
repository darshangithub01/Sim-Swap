import sys
import pytest
from fastapi.testclient import TestClient
from pathlib import Path

# repo/ (parent of tests/) on sys.path
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from app.main import app

@pytest.fixture(scope="session")
def client():
    with TestClient(app) as c:
        yield c
