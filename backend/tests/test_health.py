from fastapi.testclient import TestClient

from app.database import get_db
from app.main import app


def test_health_works_without_the_database():
    def broken_database():
        raise AssertionError("/health must not use the database")

    app.dependency_overrides[get_db] = broken_database
    try:
        response = TestClient(app).get("/health")
    finally:
        app.dependency_overrides.clear()

    assert response.status_code == 200
    assert response.json() == {"status": "ok"}
