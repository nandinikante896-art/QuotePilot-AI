"""Phase 3 tests for document parsing (PDF, DOCX, XLSX, TXT) and inquiry APIs."""

from __future__ import annotations

from dataclasses import replace
import io

import docx
import fitz  # PyMuPDF
import pandas as pd
import pytest
from fastapi.testclient import TestClient
from sqlalchemy.orm import sessionmaker

from backend.config import settings
from backend.main import app
from database.base import Base
from database.session import build_engine, get_db
from document_processing.extractor import DocumentExtractionError, extract_inquiry_text


def _make_sample_pdf_bytes(text: str) -> bytes:
    doc = fitz.open()
    page = doc.new_page()
    page.insert_text((72, 72), text)
    pdf_bytes = doc.tobytes()
    doc.close()
    return pdf_bytes


def _make_sample_docx_bytes(lines: list[str]) -> bytes:
    document = docx.Document()
    for line in lines:
        document.add_paragraph(line)
    buf = io.BytesIO()
    document.save(buf)
    return buf.getvalue()


def _make_sample_xlsx_bytes() -> bytes:
    df = pd.DataFrame(
        [
            {"Item": "16A SP MCB", "Qty": 25, "Unit": "Nos"},
            {"Item": "2.5 sq.mm Copper Wire", "Qty": 10, "Unit": "Coil"},
        ]
    )
    buf = io.BytesIO()
    with pd.ExcelWriter(buf, engine="openpyxl") as writer:
        df.to_excel(writer, index=False, sheet_name="RFQ")
    return buf.getvalue()


def test_extractors_for_all_supported_formats():
    # TXT
    stype, txt = extract_inquiry_text("rfq.txt", b"Need 10 nos 16A MCB")
    assert stype == "txt"
    assert "16A MCB" in txt

    # PDF
    pdf_bytes = _make_sample_pdf_bytes("Need 20 nos 32A TPN MCB")
    stype, pdf_txt = extract_inquiry_text("rfq.pdf", pdf_bytes)
    assert stype == "pdf"
    assert "32A TPN MCB" in pdf_txt

    # DOCX
    docx_bytes = _make_sample_docx_bytes(["RFQ Header", "40A RCCB - 5 Nos"])
    stype, docx_txt = extract_inquiry_text("rfq.docx", docx_bytes)
    assert stype == "docx"
    assert "40A RCCB - 5 Nos" in docx_txt

    # XLSX
    xlsx_bytes = _make_sample_xlsx_bytes()
    stype, xlsx_txt = extract_inquiry_text("rfq.xlsx", xlsx_bytes)
    assert stype == "xlsx"
    assert "16A SP MCB" in xlsx_txt
    assert "2.5 sq.mm Copper Wire" in xlsx_txt


def test_extractor_rejects_invalid_and_oversized_files():
    with pytest.raises(DocumentExtractionError):
        extract_inquiry_text("script.exe", b"MZ...")

    with pytest.raises(DocumentExtractionError):
        extract_inquiry_text("empty.txt", b"")

    with pytest.raises(DocumentExtractionError):
        extract_inquiry_text("huge.txt", b"a" * (2 * 1024 * 1024), max_size_mb=1)


@pytest.fixture()
def inquiry_client(tmp_path, monkeypatch):
    db_file = tmp_path / "test_phase3.db"
    upload_dir = tmp_path / "uploads"
    import services.inquiry_service as inq_svc
    monkeypatch.setattr(inq_svc, "settings", replace(settings, upload_dir=str(upload_dir)))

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
            "full_name": "Inquiry Tester",
            "email": "inq@test.local",
            "password": "Password@123",
            "company_name": "Test MEP Corp",
        },
    )
    token = reg.json()["access_token"]
    headers = {"Authorization": f"Bearer {token}"}

    try:
        yield client, headers
    finally:
        app.dependency_overrides.clear()
        engine.dispose()


def test_inquiry_upload_manual_and_update_endpoints(inquiry_client):
    client, headers = inquiry_client

    # Upload PDF
    pdf_bytes = _make_sample_pdf_bytes("Supply 15 nos 100A 4P MCCB")
    up_resp = client.post(
        "/api/v1/inquiries/upload",
        headers=headers,
        files={"file": ("client_rfq.pdf", pdf_bytes, "application/pdf")},
    )
    assert up_resp.status_code == 201
    uploaded = up_resp.json()
    assert uploaded["source_type"] == "pdf"
    assert "100A 4P MCCB" in uploaded["raw_text"]
    assert uploaded["processing_time_ms"] >= 1

    # Reject disallowed extension
    bad_resp = client.post(
        "/api/v1/inquiries/upload",
        headers=headers,
        files={"file": ("bad.bat", b"echo hi", "text/plain")},
    )
    assert bad_resp.status_code == 400

    # Manual inquiry
    man_resp = client.post(
        "/api/v1/inquiries/manual",
        headers=headers,
        json={
            "raw_text": "Need 50 nos 16A SP MCB urgently",
            "delivery_requirements": "Deliver within 3 days",
        },
    )
    assert man_resp.status_code == 201
    man_id = man_resp.json()["id"]

    # Update inquiry corrections
    upd_resp = client.put(
        f"/api/v1/inquiries/{man_id}",
        headers=headers,
        json={
            "raw_text": "Need 60 nos 16A SP MCB urgently",
            "installation_requirements": "Supply only",
        },
    )
    assert upd_resp.status_code == 200
    assert "60 nos" in upd_resp.json()["raw_text"]
    assert upd_resp.json()["installation_requirements"] == "Supply only"

    # List all inquiries
    listed = client.get("/api/v1/inquiries", headers=headers).json()
    assert len(listed) == 2
