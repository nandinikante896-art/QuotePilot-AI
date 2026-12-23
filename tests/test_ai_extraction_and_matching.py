"""Phase 4 tests for AI/demo requirement extraction and fuzzy catalog matching."""

from __future__ import annotations

from decimal import Decimal

import pytest
from fastapi.testclient import TestClient
from sqlalchemy.orm import sessionmaker

from ai_engine.extractor import extract_with_demo_rules
from ai_engine.matcher import match_item_to_catalog
from backend.main import app
from database.base import Base
from database.session import build_engine, get_db
from models import orm
from sample_data.demo_data import DEMO_INQUIRY_TEXTS


def test_demo_rule_based_extraction_parses_sample_rfq_and_metadata():
    sample = DEMO_INQUIRY_TEXTS[0]["text"]
    result = extract_with_demo_rules(sample)

    assert result.mode == "demo_rule_based"
    assert len(result.items) == 8
    assert result.items[0].quantity == Decimal("45")
    assert result.items[0].unit == "Nos"
    assert "16A Single Pole MCB" in result.items[0].product_name
    assert result.delivery_requirements is not None
    assert "Hinjewadi" in result.delivery_requirements
    assert result.installation_requirements is not None
    assert result.additional_instructions is not None


def test_demo_rule_based_extraction_parses_xlsx_pipe_rows():
    xlsx_text = (
        "--- Sheet: RFQ ---\n"
        "Item | Qty | Unit\n"
        "16A SP MCB | 25 | Nos\n"
        "2.5 sq.mm Copper Wire | 10 | Coil\n"
    )
    result = extract_with_demo_rules(xlsx_text)
    assert len(result.items) == 2
    assert result.items[0].quantity == Decimal("25")
    assert result.items[1].unit == "Coil"


def test_fuzzy_matcher_confidence_and_never_auto_selects_unmatched():
    catalog = [
        orm.Product(
            id=1,
            company_id=1,
            sku="SWG-MCB-16SP",
            name="16A Single Pole MCB (C-Curve, 10kA)",
            category="Switchgear & Protection",
            specifications="16A, 1P, 240V AC, C-curve",
            unit="Nos",
            unit_price=Decimal("185.00"),
            gst_rate=Decimal("18.00"),
            availability_status="in_stock",
        ),
        orm.Product(
            id=2,
            company_id=1,
            sku="LGT-PNL-36W",
            name="36W 2x2 Recessed LED Panel Light (6500K, IP20)",
            category="Lighting & Luminaires",
            specifications="36W, 3600 lumens, 6500K",
            unit="Nos",
            unit_price=Decimal("1480.00"),
            gst_rate=Decimal("18.00"),
            availability_status="in_stock",
        ),
    ]

    # High confidence match
    high = match_item_to_catalog("16A Single Pole MCB C-Curve 10kA", None, catalog)
    assert high.match_status == "high_confidence"
    assert high.best_product_id == 1
    assert high.best_confidence >= 75.0
    assert len(high.alternatives) == 2

    # Unrelated item must remain unmatched (never auto-selected)
    unmatched = match_item_to_catalog("Diesel Generator 500kVA Acoustic Canopy", None, catalog)
    assert unmatched.match_status == "unmatched"
    assert unmatched.best_product_id is None
    assert unmatched.best_confidence < 45.0


@pytest.fixture()
def extraction_client(tmp_path):
    db_file = tmp_path / "test_phase4.db"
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
            "full_name": "AI Tester",
            "email": "ai@test.local",
            "password": "Password@123",
            "company_name": "AI Test Electricals",
        },
    )
    headers = {"Authorization": f"Bearer {reg.json()['access_token']}"}
    # Load 30 demo products + 4 sample inquiries
    demo_resp = client.post("/api/v1/demo/load", headers=headers)
    assert demo_resp.status_code == 200

    try:
        yield client, headers
    finally:
        app.dependency_overrides.clear()
        engine.dispose()


def test_extraction_and_human_confirmation_workflow(extraction_client):
    client, headers = extraction_client

    # Create a manual inquiry with 1 clear match + 1 unknown item
    inq = client.post(
        "/api/v1/inquiries/manual",
        headers=headers,
        json={
            "raw_text": (
                "1. 16A Single Pole MCB C-Curve 10kA - 12 Nos\n"
                "2. Custom Hydraulic Busbar Bending Machine - 1 Nos\n"
                "Delivery: Within 4 days."
            )
        },
    )
    assert inq.status_code == 201
    inq_id = inq.json()["id"]

    # Run extraction & matching
    ext_resp = client.post(f"/api/v1/inquiries/{inq_id}/extract", headers=headers)
    assert ext_resp.status_code == 200
    data = ext_resp.json()
    assert data["total_items"] == 2
    assert data["high_confidence_count"] == 1
    assert data["unmatched_count"] == 1

    first_item, second_item = data["items"]
    assert first_item["matched_sku"] == "SWG-MCB-16SP"
    assert second_item["matched_product_id"] is None  # Never auto-selected!

    # Human confirms/overrides second item with a real catalog product
    catalog = client.get("/api/v1/catalog/products", headers=headers).json()
    chosen_prod_id = catalog[0]["id"]

    upd_resp = client.put(
        f"/api/v1/inquiries/{inq_id}/items/{second_item['id']}",
        headers=headers,
        json={
            "quantity": 2.0,
            "matched_product_id": chosen_prod_id,
            "match_status": "confirmed",
        },
    )
    assert upd_resp.status_code == 200
    updated = upd_resp.json()
    assert updated["human_corrected"] is True
    assert updated["match_status"] == "confirmed"
    assert updated["matched_product_id"] == chosen_prod_id
