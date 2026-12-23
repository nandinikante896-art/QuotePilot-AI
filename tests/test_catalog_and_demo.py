"""Phase 2 tests for Product Catalog CRUD, CSV import/export, Customers, and Demo Data."""

from __future__ import annotations

import pytest
from fastapi.testclient import TestClient
from sqlalchemy.orm import sessionmaker

from backend.main import app
from database.base import Base
from database.session import build_engine, get_db
from sample_data.demo_data import DEMO_CUSTOMERS, DEMO_INQUIRY_TEXTS, DEMO_PRODUCTS


@pytest.fixture()
def auth_client(tmp_path):
    """Return an authenticated TestClient + auth headers backed by an isolated SQLite DB."""
    db_file = tmp_path / "test_phase2.db"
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
            "full_name": "Catalog Tester",
            "email": "catalog@test.local",
            "password": "Password@123",
            "company_name": "Test Electrical Supply",
        },
    )
    assert reg.status_code == 201
    token = reg.json()["access_token"]
    headers = {"Authorization": f"Bearer {token}"}

    try:
        yield client, headers
    finally:
        app.dependency_overrides.clear()
        engine.dispose()


def test_demo_data_counts():
    assert len(DEMO_PRODUCTS) == 30
    assert len(DEMO_CUSTOMERS) == 5
    assert len(DEMO_INQUIRY_TEXTS) == 4


def test_load_demo_data_is_idempotent(auth_client):
    client, headers = auth_client

    first = client.post("/api/v1/demo/load", headers=headers)
    assert first.status_code == 200
    body1 = first.json()
    assert body1["products_added"] == 30
    assert body1["customers_added"] == 5
    assert body1["inquiries_added"] == 4

    # Calling again must not duplicate rows
    second = client.post("/api/v1/demo/load", headers=headers)
    assert second.status_code == 200
    body2 = second.json()
    assert body2["products_added"] == 0
    assert body2["customers_added"] == 0
    assert body2["inquiries_added"] == 0

    # Dashboard summary must reflect 30 products, 5 customers, 4 inquiries
    summary = client.get("/api/v1/dashboard/summary", headers=headers).json()
    assert summary["total_products"] == 30
    assert summary["total_customers"] == 5
    assert summary["total_inquiries"] == 4


def test_product_crud_and_filtering(auth_client):
    client, headers = auth_client

    # Create
    create_resp = client.post(
        "/api/v1/catalog/products",
        headers=headers,
        json={
            "sku": "tst-mcb-63",
            "name": "63A 4-Pole Isolator",
            "category": "Switchgear & Protection",
            "specifications": "63A, 4P, 415V AC",
            "unit": "Nos",
            "unit_price": 750.5,
            "gst_rate": 18.0,
            "availability_status": "in_stock",
            "lead_time_days": 2,
        },
    )
    assert create_resp.status_code == 201
    created = create_resp.json()
    assert created["sku"] == "TST-MCB-63"
    product_id = created["id"]

    # Duplicate SKU rejected
    dup_resp = client.post(
        "/api/v1/catalog/products",
        headers=headers,
        json={
            "sku": "TST-MCB-63",
            "name": "Duplicate",
            "category": "Switchgear & Protection",
            "unit_price": 100.0,
        },
    )
    assert dup_resp.status_code == 400

    # Negative price rejected by Pydantic validation
    neg_resp = client.post(
        "/api/v1/catalog/products",
        headers=headers,
        json={
            "sku": "NEG-01",
            "name": "Invalid Price",
            "category": "Test",
            "unit_price": -10.0,
        },
    )
    assert neg_resp.status_code == 422

    # Search filter
    search_resp = client.get(
        "/api/v1/catalog/products",
        headers=headers,
        params={"search": "Isolator"},
    )
    assert search_resp.status_code == 200
    assert len(search_resp.json()) == 1

    # Update
    upd_resp = client.put(
        f"/api/v1/catalog/products/{product_id}",
        headers=headers,
        json={"unit_price": 820.0, "availability_status": "low_stock"},
    )
    assert upd_resp.status_code == 200
    assert upd_resp.json()["unit_price"] == 820.0
    assert upd_resp.json()["availability_status"] == "low_stock"

    # Delete
    del_resp = client.delete(f"/api/v1/catalog/products/{product_id}", headers=headers)
    assert del_resp.status_code == 204
    after = client.get("/api/v1/catalog/products", headers=headers).json()
    assert len(after) == 0


def test_csv_export_and_import(auth_client):
    client, headers = auth_client

    csv_payload = (
        "sku,name,category,specifications,unit,unit_price,gst_rate,availability_status,lead_time_days\n"
        "CSV-001,10A SP MCB,Switchgear & Protection,10A 1P 240V,Nos,175.00,18.00,in_stock,2\n"
        "CSV-002,Invalid Negative Price,Cables & Wires,Spec,Meter,-50,18,in_stock,1\n"
        "CSV-003,20W LED Batten,Lighting & Luminaires,20W 6500K,Nos,320.00,18.00,in_stock,3\n"
    ).encode("utf-8")

    imp_resp = client.post(
        "/api/v1/catalog/products/import",
        headers=headers,
        files={"file": ("catalog.csv", csv_payload, "text/csv")},
    )
    assert imp_resp.status_code == 200
    imp_data = imp_resp.json()
    assert imp_data["created"] == 2
    assert imp_data["skipped"] == 1
    assert len(imp_data["errors"]) == 1

    # Reject non-CSV extension
    bad_ext = client.post(
        "/api/v1/catalog/products/import",
        headers=headers,
        files={"file": ("malware.exe", b"not-csv", "application/octet-stream")},
    )
    assert bad_ext.status_code == 400

    # Export CSV
    exp_resp = client.get("/api/v1/catalog/products/export", headers=headers)
    assert exp_resp.status_code == 200
    assert "text/csv" in exp_resp.headers["content-type"]
    assert "CSV-001" in exp_resp.text
    assert "CSV-003" in exp_resp.text


def test_customer_create_and_list(auth_client):
    client, headers = auth_client

    resp = client.post(
        "/api/v1/customers",
        headers=headers,
        json={
            "name": "Metro Infra MEP",
            "contact_person": "Kiran Patel",
            "email": "kiran@metroinfra.local",
            "gstin": "27aabcm1234a1z5",
        },
    )
    assert resp.status_code == 201
    assert resp.json()["gstin"] == "27AABCM1234A1Z5"

    listed = client.get("/api/v1/customers", headers=headers).json()
    assert len(listed) == 1
    assert listed[0]["name"] == "Metro Infra MEP"
