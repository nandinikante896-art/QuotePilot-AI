"""Phase 1 tests for authentication, security helpers, and FastAPI endpoints."""

from __future__ import annotations

from decimal import Decimal

import pytest
from fastapi.testclient import TestClient
from sqlalchemy.orm import sessionmaker

from backend.main import app
from backend.security import hash_password, verify_password
from database.base import Base
from database.session import build_engine, get_db
from models import orm


@pytest.fixture()
def client_and_session(tmp_path):
    """Create a TestClient backed by an isolated temporary SQLite database."""
    db_file = tmp_path / "test_api.db"
    engine = build_engine(f"sqlite:///{db_file.as_posix()}")
    Base.metadata.create_all(bind=engine)
    TestingSession = sessionmaker(autocommit=False, autoflush=False, bind=engine, future=True)

    def _override_get_db():
        db = TestingSession()
        try:
            yield db
        finally:
            db.close()

    app.dependency_overrides[get_db] = _override_get_db
    # Instantiate without context manager to avoid running default DB lifespan hook.
    client = TestClient(app)
    session = TestingSession()
    try:
        yield client, session
    finally:
        session.close()
        app.dependency_overrides.clear()
        engine.dispose()


def test_password_hashing_roundtrip():
    raw = "StrongTestPass!2026"
    hashed = hash_password(raw)
    assert hashed != raw
    assert verify_password(raw, hashed) is True
    assert verify_password("wrong-password", hashed) is False


def test_health_endpoint_hides_secrets(client_and_session):
    client, _ = client_and_session
    response = client.get("/api/v1/health")
    assert response.status_code == 200
    body = response.json()
    assert body["status"] == "ok"
    assert body["database_connected"] is True
    assert "llm_api_key" not in body
    assert "secret_key" not in body


def test_roadmap_endpoint(client_and_session):
    client, _ = client_and_session
    response = client.get("/api/v1/system/roadmap")
    assert response.status_code == 200
    data = response.json()
    assert data["current_phase"] >= 1
    assert len(data["phases"]) == 8
    assert data["phases"][0]["status"] == "completed"


def test_register_login_me_and_duplicate_protection(client_and_session):
    client, _ = client_and_session

    # Register
    reg_payload = {
        "full_name": "Priya Nair",
        "email": "priya@example.com",
        "password": "Password@123",
        "company_name": "Nair Electricals",
    }
    reg_resp = client.post("/api/v1/auth/register", json=reg_payload)
    assert reg_resp.status_code == 201
    token = reg_resp.json()["access_token"]
    assert reg_resp.json()["company"]["name"] == "Nair Electricals"

    # Duplicate email must fail with 409
    dup_resp = client.post("/api/v1/auth/register", json=reg_payload)
    assert dup_resp.status_code == 409

    # Wrong password must fail with 401
    bad_login = client.post(
        "/api/v1/auth/login",
        json={"email": "priya@example.com", "password": "IncorrectPassword"},
    )
    assert bad_login.status_code == 401

    # Valid login succeeds
    ok_login = client.post(
        "/api/v1/auth/login",
        json={"email": "priya@example.com", "password": "Password@123"},
    )
    assert ok_login.status_code == 200

    # Protected endpoint requires bearer token
    unauth_me = client.get("/api/v1/auth/me")
    assert unauth_me.status_code == 401

    # Protected endpoint succeeds with valid token
    me_resp = client.get(
        "/api/v1/auth/me",
        headers={"Authorization": f"Bearer {token}"},
    )
    assert me_resp.status_code == 200
    assert me_resp.json()["user"]["email"] == "priya@example.com"


def test_dashboard_summary_uses_real_db_counts(client_and_session):
    client, db = client_and_session

    reg = client.post(
        "/api/v1/auth/register",
        json={
            "full_name": "Rohan Shah",
            "email": "rohan@example.com",
            "password": "Password@123",
            "company_name": "Shah MEP Solutions",
        },
    )
    token = reg.json()["access_token"]
    company_id = reg.json()["company"]["id"]
    headers = {"Authorization": f"Bearer {token}"}

    # Initially empty workspace must report honest zeros and null avg processing time
    empty_resp = client.get("/api/v1/dashboard/summary", headers=headers)
    assert empty_resp.status_code == 200
    empty_data = empty_resp.json()
    assert empty_data["total_quotations"] == 0
    assert empty_data["estimated_quotation_value"] == 0.0
    assert empty_data["avg_processing_time_seconds"] is None
    assert len(empty_data["table_counts"]) == 10
    assert len(empty_data["recent_activity"]) >= 1  # USER_REGISTERED logged

    # Add real quotations (one approved, one rejected)
    db.add_all(
        [
            orm.Quotation(
                company_id=company_id,
                quotation_number="QT-TEST-001",
                status="approved",
                grand_total=Decimal("15000.00"),
            ),
            orm.Quotation(
                company_id=company_id,
                quotation_number="QT-TEST-002",
                status="pending_approval",
                grand_total=Decimal("5000.50"),
            ),
            orm.Quotation(
                company_id=company_id,
                quotation_number="QT-TEST-003",
                status="rejected",
                grand_total=Decimal("99999.00"),  # Must be excluded from estimated value
            ),
        ]
    )
    db.commit()

    resp = client.get("/api/v1/dashboard/summary", headers=headers)
    assert resp.status_code == 200
    data = resp.json()
    assert data["total_quotations"] == 3
    assert data["approved_quotations"] == 1
    assert data["pending_approvals"] == 1
    assert data["rejected_quotations"] == 1
    assert data["estimated_quotation_value"] == 20000.5
