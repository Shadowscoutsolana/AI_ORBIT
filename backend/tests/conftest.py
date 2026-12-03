import os

os.environ["DATABASE_URL"] = "sqlite:///./test_orbit.db"

import pytest
from fastapi.testclient import TestClient

from app.db.base import Base
from app.db.session import engine
from app.main import app as fastapi_app
from app import models  # noqa: F401


@pytest.fixture()
def client():
    Base.metadata.drop_all(engine)
    Base.metadata.create_all(engine)
    yield TestClient(fastapi_app)
    Base.metadata.drop_all(engine)
