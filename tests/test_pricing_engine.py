"""Phase 5 tests for deterministic Decimal pricing, GST, discounts, and quotation APIs."""

from __future__ import annotations

from decimal import Decimal

import pytest
from fastapi.testclient import TestClient
from sqlalchemy.orm import sessionmaker

from backend.main import app
from database.base import Base
from database.session import build_engine, get_db
from pricing.engine import (
    LinePricingInput,
    PricingValidationError,
    calculate_quotation_pricing,
)


def test_deterministic_pricing_exact_decimal_math():
    lines = [
        LinePricingInput(
            line_number=1,
            product_id=1,
            sku="SWG-MCB-16SP",
            product_name="16A SP MCB",
            description=None,
            unit="Nos",
            quantity=Decimal("10"),
            unit_price=Decimal("185.00"),
            gst_rate=Decimal("18.00"),
            discount_percent=Decimal("10.00"),  # 1850 - 185 = 1665.00
        ),
        LinePricingInput(
            line_number=2,
            product_id=2,
            sku="CAB-FR-25SQ",
            product_name="2.5 sq.mm Wire",
            description=None,
            unit="Coil",
            quantity=Decimal("2"),
            unit_price=Decimal("2380.00"),
            gst_rate=Decimal("12.00"),  # mixed GST rate: 4760.00
            discount_percent=Decimal("0.00"),
        ),
    ]

    # Subtotal = 1665.00 + 4760.00 = 6425.00
    # Quotation discount 5% = 321.25 -> Taxable = 6103.75
    # Line 1 taxable: 1665.00 - 83.25 = 1581.75 -> GST 18% = 284.72 (284.715 rounded HALF_UP)
    # Line 2 taxable: 4760.00 - 238.00 = 4522.00 -> GST 12% = 542.64
    # Total GST = 827.36, Additional = 250.00 -> Grand Total = 7181.11
    res = calculate_quotation_pricing(
        lines,
        quotation_discount_percent=Decimal("5.00"),
        additional_charges=Decimal("250.00"),
    )

    assert res.subtotal == Decimal("6425.00")
    assert res.discount_amount == Decimal("321.25")
    assert res.taxable_amount == Decimal("6103.75")
    assert res.gst_amount == Decimal("827.36")
    assert res.additional_charges == Decimal("250.00")
    assert res.grand_total == Decimal("7181.11")


def test_pricing_validation_rejects_invalid_inputs():
    with pytest.raises(PricingValidationError):
        calculate_quotation_pricing([])

    with pytest.raises(PricingValidationError):
        calculate_quotation_pricing(
            [
                LinePricingInput(
                    line_number=1,
                    product_id=None,
                    sku=None,
                    product_name="Bad Qty",
                    description=None,
                    unit="Nos",
                    quantity=Decimal("0"),
                    unit_price=Decimal("100"),
                    gst_rate=Decimal("18"),
                )
            ]
        )

    with pytest.raises(PricingValidationError):
        calculate_quotation_pricing(
            [
                LinePricingInput(
                    line_number=1,
                    product_id=None,
                    sku=None,
                    product_name="Item",
                    description=None,
                    unit="Nos",
                    quantity=Decimal("1"),
                    unit_price=Decimal("100"),
                    gst_rate=Decimal("18"),
                )
            ],
            quotation_discount_percent=Decimal("120"),
        )


@pytest.fixture()
def pricing_client(tmp_path):
    db_file = tmp_path / "test_phase5.db"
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
            "full_name": "Pricing Tester",
            "email": "pricing@test.local",
            "password": "Password@123",
            "company_name": "Pricing Test Corp",
        },
    )
    headers = {"Authorization": f"Bearer {reg.json()['access_token']}"}
    client.post("/api/v1/demo/load", headers=headers)

    try:
        yield client, headers
    finally:
        app.dependency_overrides.clear()
        engine.dispose()


def test_quotation_from_inquiry_and_recalculate_api(pricing_client):
    client, headers = pricing_client

    # Create manual inquiry with known demo catalog items
    inq = client.post(
        "/api/v1/inquiries/manual",
        headers=headers,
        json={"raw_text": "1. 16A Single Pole MCB C-Curve 10kA - 10 Nos\n2. 20W 4ft LED Batten Tube Light - 5 Nos"},
    )
    inq_id = inq.json()["id"]

    # Extract & match
    ext = client.post(f"/api/v1/inquiries/{inq_id}/extract", headers=headers)
    assert ext.status_code == 200
    assert ext.json()["high_confidence_count"] == 2

    # Generate draft quotation: (10 * 185) + (5 * 340) = 1850 + 1700 = 3550
    # GST 18% on 3550 = 639.00; Additional = 100.00 -> Grand Total = 4289.00
    q_resp = client.post(
        f"/api/v1/quotations/from-inquiry/{inq_id}",
        headers=headers,
        json={"discount_percent": 0.0, "additional_charges": 100.0},
    )
    assert q_resp.status_code == 201
    q = q_resp.json()
    assert q["status"] == "draft"
    assert q["subtotal"] == 3550.0
    assert q["gst_amount"] == 639.0
    assert q["grand_total"] == 4289.0

    # Recalculate with 10% quotation discount
    # Taxable = 3550 - 355 = 3195.00; GST 18% = 575.10; Additional = 100 -> Grand = 3870.10
    rec_resp = client.put(
        f"/api/v1/quotations/{q['id']}/recalculate",
        headers=headers,
        json={"discount_percent": 10.0, "additional_charges": 100.0},
    )
    assert rec_resp.status_code == 200
    rec = rec_resp.json()
    assert rec["discount_amount"] == 355.0
    assert rec["taxable_amount"] == 3195.0
    assert rec["gst_amount"] == 575.1
    assert rec["grand_total"] == 3870.1

    # Preview endpoint
    prev = client.post(
        "/api/v1/pricing/preview",
        headers=headers,
        json={
            "lines": [{"product_name": "Test", "quantity": 2, "unit_price": 500, "gst_rate": 18}],
            "discount_percent": 0,
            "additional_charges": 0,
        },
    )
    assert prev.status_code == 200
    assert prev.json()["grand_total"] == 1180.0
