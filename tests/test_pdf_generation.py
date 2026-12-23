"""Phase 6 tests for ReportLab quotation PDF generation and download endpoints."""

from __future__ import annotations

from dataclasses import replace
from pathlib import Path

import pytest
from fastapi.testclient import TestClient
from sqlalchemy.orm import sessionmaker

from backend.config import settings
from backend.main import app
from database.base import Base
from database.session import build_engine, get_db


@pytest.fixture()
def pdf_client(tmp_path, monkeypatch):
    db_file = tmp_path / "test_phase6.db"
    quotes_dir = tmp_path / "generated_quotes"
    import services.quotation_service as q_svc

    monkeypatch.setattr(
        q_svc,
        "settings",
        replace(settings, generated_quotes_dir=str(quotes_dir)),
    )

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
            "full_name": "PDF Tester",
            "email": "pdf@test.local",
            "password": "Password@123",
            "company_name": "PDF Test Switchgear Pvt. Ltd.",
        },
    )
    headers = {"Authorization": f"Bearer {reg.json()['access_token']}"}
    client.post("/api/v1/demo/load", headers=headers)

    try:
        yield client, headers
    finally:
        app.dependency_overrides.clear()
        engine.dispose()


def test_generate_and_download_quotation_pdf(pdf_client):
    client, headers = pdf_client

    inq = client.post(
        "/api/v1/inquiries/manual",
        headers=headers,
        json={"raw_text": "1. 16A Single Pole MCB C-Curve 10kA - 10 Nos\n2. 32A TPN MCB 4-Pole - 4 Nos"},
    )
    inq_id = inq.json()["id"]
    client.post(f"/api/v1/inquiries/{inq_id}/extract", headers=headers)

    q_resp = client.post(
        f"/api/v1/quotations/from-inquiry/{inq_id}",
        headers=headers,
        json={"discount_percent": 5.0, "additional_charges": 150.0},
    )
    assert q_resp.status_code == 201
    quote_id = q_resp.json()["id"]

    # Generate PDF
    gen_resp = client.post(f"/api/v1/quotations/{quote_id}/generate-pdf", headers=headers)
    assert gen_resp.status_code == 200
    pdf_path = gen_resp.json()["pdf_path"]
    assert pdf_path is not None
    assert Path(pdf_path).is_file()

    # Download PDF
    dl_resp = client.get(f"/api/v1/quotations/{quote_id}/pdf", headers=headers)
    assert dl_resp.status_code == 200
    assert dl_resp.headers["content-type"] == "application/pdf"
    assert dl_resp.content.startswith(b"%PDF-")
    assert len(dl_resp.content) > 1000
