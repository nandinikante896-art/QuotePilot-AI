"""Phase 7 tests for human approval workflow, revision tracking, and quotation history."""

from __future__ import annotations

from datetime import date

import pytest
from fastapi.testclient import TestClient
from sqlalchemy.orm import sessionmaker

from backend.main import app
from database.base import Base
from database.session import build_engine, get_db


@pytest.fixture()
def approval_client(tmp_path):
    db_file = tmp_path / "test_phase7.db"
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
    client = TestClient(app)

    reg = client.post(
        "/api/v1/auth/register",
        json={
            "full_name": "Approval Manager",
            "email": "approver@test.local",
            "password": "Password@123",
            "company_name": "Approval Test Corp",
        },
    )
    headers = {"Authorization": f"Bearer {reg.json()['access_token']}"}
    client.post("/api/v1/demo/load", headers=headers)

    try:
        yield client, headers
    finally:
        app.dependency_overrides.clear()
        engine.dispose()


def _create_draft_quote(client, headers) -> dict:
    inq = client.post(
        "/api/v1/inquiries/manual",
        headers=headers,
        json={"raw_text": "1. 16A Single Pole MCB C-Curve 10kA - 10 Nos"},
    )
    inq_id = inq.json()["id"]
    client.post(f"/api/v1/inquiries/{inq_id}/extract", headers=headers)
    q_resp = client.post(
        f"/api/v1/quotations/from-inquiry/{inq_id}",
        headers=headers,
        json={"discount_percent": 0.0, "additional_charges": 0.0},
    )
    assert q_resp.status_code == 201
    return q_resp.json()


def test_approval_workflow_and_revision_tracking(approval_client):
    client, headers = approval_client
    q = _create_draft_quote(client, headers)
    qid = q["id"]

    # Submit for approval
    sub_resp = client.post(f"/api/v1/quotations/{qid}/submit-approval", headers=headers)
    assert sub_resp.status_code == 200
    assert sub_resp.json()["status"] == "pending_approval"

    # Approve with reviewer comment
    app_resp = client.post(
        f"/api/v1/quotations/{qid}/review",
        headers=headers,
        json={"decision": "approved", "comments": "Verified prices and GST."},
    )
    assert app_resp.status_code == 200
    approved = app_resp.json()
    assert approved["status"] == "approved"
    assert len(approved["approval_records"]) == 1
    assert approved["approval_records"][0]["reviewer_name"] == "Approval Manager"
    assert approved["approval_records"][0]["comments"] == "Verified prices and GST."

    # Approved quotation cannot be silently recalculated without creating a revision
    blocked = client.put(
        f"/api/v1/quotations/{qid}/recalculate",
        headers=headers,
        json={"discount_percent": 15.0, "additional_charges": 0.0},
    )
    assert blocked.status_code == 400

    # Create revision v2
    rev_resp = client.post(f"/api/v1/quotations/{qid}/revise", headers=headers)
    assert rev_resp.status_code == 200
    revised = rev_resp.json()
    assert revised["version"] == 2
    assert revised["status"] == "revised"

    # Reject workflow on a second quote
    q2 = _create_draft_quote(client, headers)
    client.post(f"/api/v1/quotations/{q2['id']}/submit-approval", headers=headers)
    rej = client.post(
        f"/api/v1/quotations/{q2['id']}/review",
        headers=headers,
        json={"decision": "rejected", "comments": "Customer cancelled inquiry."},
    )
    assert rej.status_code == 200
    assert rej.json()["status"] == "rejected"

    # History search & status + date filter
    today_str = date.today().isoformat()
    filtered = client.get(
        "/api/v1/quotations",
        headers=headers,
        params={"status": "rejected", "start_date": today_str, "end_date": today_str},
    )
    assert filtered.status_code == 200
    assert len(filtered.json()) == 1
    assert filtered.json()[0]["id"] == q2["id"]
