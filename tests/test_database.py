"""Phase 1 tests for the SQLAlchemy database schema, constraints, and relationships."""

from __future__ import annotations

from datetime import date
from decimal import Decimal

import pytest
from sqlalchemy import inspect
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import sessionmaker

from database.base import Base
from database.session import build_engine
from models import orm

EXPECTED_TABLES = {
    "companies",
    "users",
    "customers",
    "products",
    "inquiries",
    "extracted_inquiry_items",
    "quotations",
    "quotation_items",
    "approval_records",
    "audit_logs",
}


@pytest.fixture()
def db_session(tmp_path):
    """Provide an isolated temporary SQLite database session for each test."""
    db_file = tmp_path / "test_schema.db"
    engine = build_engine(f"sqlite:///{db_file.as_posix()}")
    Base.metadata.create_all(bind=engine)
    TestingSession = sessionmaker(autocommit=False, autoflush=False, bind=engine, future=True)
    session = TestingSession()
    try:
        yield session
    finally:
        session.close()
        engine.dispose()


def test_all_core_tables_created(db_session):
    """All 10 required database tables must be created cleanly."""
    inspector = inspect(db_session.bind)
    existing_tables = set(inspector.get_table_names())
    assert EXPECTED_TABLES.issubset(existing_tables)


def test_foreign_keys_enforced_in_sqlite(db_session):
    """Inserting a user with a non-existent company_id must fail."""
    bad_user = orm.User(
        company_id=99999,
        email="orphan@example.com",
        full_name="Orphan User",
        hashed_password="fake-hash-for-test",
    )
    db_session.add(bad_user)
    with pytest.raises(IntegrityError):
        db_session.commit()
    db_session.rollback()


def test_relationships_and_decimal_precision(db_session):
    """Verify full relationship graph and exact Decimal storage for money fields."""
    company = orm.Company(name="Test Switchgear Supply", is_demo=True)
    db_session.add(company)
    db_session.flush()

    user = orm.User(
        company_id=company.id,
        email="estimator@test.local",
        full_name="Test Estimator",
        hashed_password="hashed-value",
        role="admin",
    )
    customer = orm.Customer(company_id=company.id, name="Demo Infra Builders")
    product = orm.Product(
        company_id=company.id,
        sku="MCB-32A-SP",
        name="32A Single Pole MCB",
        category="Switchgear",
        unit="Nos",
        unit_price=Decimal("245.50"),
        gst_rate=Decimal("18.00"),
    )
    db_session.add_all([user, customer, product])
    db_session.flush()

    inquiry = orm.Inquiry(
        company_id=company.id,
        customer_id=customer.id,
        inquiry_number="INQ-2026-0001",
        source_type="manual",
        raw_text="Need 10 nos 32A SP MCB",
        created_by_id=user.id,
    )
    db_session.add(inquiry)
    db_session.flush()

    extracted = orm.ExtractedInquiryItem(
        inquiry_id=inquiry.id,
        line_number=1,
        product_name="32A SP MCB",
        quantity=Decimal("10.000"),
        unit="Nos",
        matched_product_id=product.id,
        match_confidence=94.5,
        match_status="high_confidence",
    )
    quotation = orm.Quotation(
        company_id=company.id,
        customer_id=customer.id,
        inquiry_id=inquiry.id,
        quotation_number="QT-2026-0001",
        status="pending_approval",
        subtotal=Decimal("2455.00"),
        taxable_amount=Decimal("2455.00"),
        gst_amount=Decimal("441.90"),
        grand_total=Decimal("2896.90"),
        valid_until=date(2027, 1, 31),
        created_by_id=user.id,
    )
    db_session.add_all([extracted, quotation])
    db_session.flush()

    q_item = orm.QuotationItem(
        quotation_id=quotation.id,
        product_id=product.id,
        line_number=1,
        sku=product.sku,
        product_name=product.name,
        unit="Nos",
        quantity=Decimal("10.000"),
        unit_price=Decimal("245.50"),
        taxable_amount=Decimal("2455.00"),
        gst_rate=Decimal("18.00"),
        gst_amount=Decimal("441.90"),
        line_total=Decimal("2896.90"),
    )
    approval = orm.ApprovalRecord(
        quotation_id=quotation.id,
        reviewer_id=user.id,
        decision="approved",
        comments="Looks accurate.",
    )
    audit = orm.AuditLog(
        company_id=company.id,
        user_id=user.id,
        action="QUOTATION_APPROVED",
        entity_type="quotation",
        entity_id=str(quotation.id),
    )
    db_session.add_all([q_item, approval, audit])
    db_session.commit()

    fetched = db_session.query(orm.Quotation).filter_by(quotation_number="QT-2026-0001").one()
    assert fetched.grand_total == Decimal("2896.90")
    assert len(fetched.items) == 1
    assert len(fetched.approval_records) == 1
    assert fetched.inquiry.extracted_items[0].matched_product.sku == "MCB-32A-SP"
