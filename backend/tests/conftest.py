import os

os.environ["DATABASE_URL"] = "sqlite:///./test_orbit.db"
os.environ.setdefault("SECRET_KEY", "test-secret-key-at-least-32-characters-long")

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import update

from app import models  # noqa: F401
from app.db.base import Base
from app.db.session import engine
from app.main import app as fastapi_app
from app.models.user import User


@pytest.fixture()
def client():
    Base.metadata.drop_all(engine)
    Base.metadata.create_all(engine)
    tc = TestClient(fastapi_app)
    tc.post(
        "/api/v1/auth/register",
        json={
            "email": "test@orbit.local",
            "name": "Test Admin",
            "password": "testpassword",
        },
    )
    with engine.begin() as conn:
        conn.execute(
            update(User)
            .where(User.email == "test@orbit.local")
            .values(role="admin")
        )
    res = tc.post(
        "/api/v1/auth/login",
        data={"username": "test@orbit.local", "password": "testpassword"},
    )
    token = res.json()["access_token"]
    tc.headers.update({"Authorization": f"Bearer {token}"})
    yield tc
    Base.metadata.drop_all(engine)