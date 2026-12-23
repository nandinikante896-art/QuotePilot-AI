"""
SQLAlchemy ORM models for QuotePilot AI.

Defines all 10 core tables required across Phases 1–8:
1. companies
2. users
3. customers
4. products
5. inquiries
6. extracted_inquiry_items
7. quotations
8. quotation_items
9. approval_records
10. audit_logs

Monetary, tax, and quantity columns use Numeric (Decimal in Python) instead of
Float to preserve deterministic financial accuracy.
"""

from __future__ import annotations

from decimal import Decimal

from sqlalchemy import (
    Boolean,
    Column,
    Date,
    DateTime,
    Float,
    ForeignKey,
    Integer,
    Numeric,
    String,
    Text,
    UniqueConstraint,
)
from sqlalchemy.orm import relationship

from database.base import Base, TimestampMixin, utc_now


class Company(TimestampMixin, Base):
    """Supplier/contractor organization operating QuotePilot AI."""

    __tablename__ = "companies"

    id = Column(Integer, primary_key=True, index=True)
    name = Column(String(200), nullable=False)
    address = Column(Text, nullable=True)
    city = Column(String(100), nullable=True)
    state = Column(String(100), nullable=True)
    country = Column(String(100), nullable=False, default="India")
    gstin = Column(String(30), nullable=True)
    email = Column(String(200), nullable=True)
    phone = Column(String(50), nullable=True)
    website = Column(String(200), nullable=True)
    logo_path = Column(String(500), nullable=True)
    default_currency = Column(String(10), nullable=False, default="INR")
    default_payment_terms = Column(String(255), nullable=True)
    default_validity_days = Column(Integer, nullable=False, default=30)
    is_demo = Column(Boolean, nullable=False, default=False)

    # Relationships
    users = relationship("User", back_populates="company", cascade="all, delete-orphan")
    customers = relationship("Customer", back_populates="company", cascade="all, delete-orphan")
    products = relationship("Product", back_populates="company", cascade="all, delete-orphan")
    inquiries = relationship("Inquiry", back_populates="company", cascade="all, delete-orphan")
    quotations = relationship("Quotation", back_populates="company", cascade="all, delete-orphan")
    audit_logs = relationship("AuditLog", back_populates="company")


class User(TimestampMixin, Base):
    """Authenticated platform user belonging to a company."""

    __tablename__ = "users"

    id = Column(Integer, primary_key=True, index=True)
    company_id = Column(Integer, ForeignKey("companies.id", ondelete="CASCADE"), nullable=False, index=True)
    email = Column(String(255), nullable=False, unique=True, index=True)
    full_name = Column(String(150), nullable=False)
    hashed_password = Column(String(500), nullable=False)
    role = Column(String(40), nullable=False, default="estimator")  # admin, manager, reviewer, estimator
    is_active = Column(Boolean, nullable=False, default=True)
    is_demo = Column(Boolean, nullable=False, default=False)

    # Relationships
    company = relationship("Company", back_populates="users")
    created_inquiries = relationship("Inquiry", back_populates="created_by")
    created_quotations = relationship("Quotation", back_populates="created_by")
    approval_records = relationship("ApprovalRecord", back_populates="reviewer")
    audit_logs = relationship("AuditLog", back_populates="user")


class Customer(TimestampMixin, Base):
    """B2B customer profile receiving quotations."""

    __tablename__ = "customers"

    id = Column(Integer, primary_key=True, index=True)
    company_id = Column(Integer, ForeignKey("companies.id", ondelete="CASCADE"), nullable=False, index=True)
    name = Column(String(200), nullable=False, index=True)
    contact_person = Column(String(150), nullable=True)
    email = Column(String(255), nullable=True)
    phone = Column(String(50), nullable=True)
    billing_address = Column(Text, nullable=True)
    shipping_address = Column(Text, nullable=True)
    gstin = Column(String(30), nullable=True)
    is_demo = Column(Boolean, nullable=False, default=False)

    # Relationships
    company = relationship("Company", back_populates="customers")
    inquiries = relationship("Inquiry", back_populates="customer")
    quotations = relationship("Quotation", back_populates="customer")


class Product(TimestampMixin, Base):
    """Company product catalog item used as the single source of truth for pricing."""

    __tablename__ = "products"
    __table_args__ = (UniqueConstraint("company_id", "sku", name="uq_company_product_sku"),)

    id = Column(Integer, primary_key=True, index=True)
    company_id = Column(Integer, ForeignKey("companies.id", ondelete="CASCADE"), nullable=False, index=True)
    sku = Column(String(80), nullable=False, index=True)
    name = Column(String(250), nullable=False, index=True)
    category = Column(String(120), nullable=False, index=True)
    specifications = Column(Text, nullable=True)
    unit = Column(String(40), nullable=False, default="Nos")
    unit_price = Column(Numeric(12, 2), nullable=False)
    gst_rate = Column(Numeric(5, 2), nullable=False, default=Decimal("18.00"))
    availability_status = Column(String(40), nullable=False, default="in_stock")
    lead_time_days = Column(Integer, nullable=True, default=3)
    is_active = Column(Boolean, nullable=False, default=True)
    is_demo = Column(Boolean, nullable=False, default=False)

    # Relationships
    company = relationship("Company", back_populates="products")
    matched_inquiry_items = relationship("ExtractedInquiryItem", back_populates="matched_product")
    quotation_items = relationship("QuotationItem", back_populates="product")


class Inquiry(TimestampMixin, Base):
    """Incoming customer RFQ/inquiry document or manually pasted text."""

    __tablename__ = "inquiries"

    id = Column(Integer, primary_key=True, index=True)
    company_id = Column(Integer, ForeignKey("companies.id", ondelete="CASCADE"), nullable=False, index=True)
    customer_id = Column(Integer, ForeignKey("customers.id", ondelete="SET NULL"), nullable=True, index=True)
    inquiry_number = Column(String(60), nullable=False, unique=True, index=True)
    source_type = Column(String(20), nullable=False)  # pdf, docx, xlsx, txt, manual
    original_filename = Column(String(255), nullable=True)
    stored_filepath = Column(String(500), nullable=True)
    raw_text = Column(Text, nullable=True)
    delivery_requirements = Column(Text, nullable=True)
    installation_requirements = Column(Text, nullable=True)
    additional_instructions = Column(Text, nullable=True)
    status = Column(String(40), nullable=False, default="received", index=True)
    extraction_mode = Column(String(40), nullable=False, default="demo_rule_based")
    processing_time_ms = Column(Integer, nullable=True)
    created_by_id = Column(Integer, ForeignKey("users.id", ondelete="SET NULL"), nullable=True)
    is_demo = Column(Boolean, nullable=False, default=False)

    # Relationships
    company = relationship("Company", back_populates="inquiries")
    customer = relationship("Customer", back_populates="inquiries")
    created_by = relationship("User", back_populates="created_inquiries")
    extracted_items = relationship(
        "ExtractedInquiryItem",
        back_populates="inquiry",
        cascade="all, delete-orphan",
        order_by="ExtractedInquiryItem.line_number",
    )
    quotations = relationship("Quotation", back_populates="inquiry")


class ExtractedInquiryItem(TimestampMixin, Base):
    """Structured product requirement extracted from a customer inquiry."""

    __tablename__ = "extracted_inquiry_items"

    id = Column(Integer, primary_key=True, index=True)
    inquiry_id = Column(Integer, ForeignKey("inquiries.id", ondelete="CASCADE"), nullable=False, index=True)
    line_number = Column(Integer, nullable=False)
    product_name = Column(String(255), nullable=False)
    specifications = Column(Text, nullable=True)
    quantity = Column(Numeric(12, 3), nullable=False, default=Decimal("1.000"))
    unit = Column(String(40), nullable=True)
    notes = Column(Text, nullable=True)
    matched_product_id = Column(Integer, ForeignKey("products.id", ondelete="SET NULL"), nullable=True, index=True)
    match_confidence = Column(Float, nullable=True)  # 0.0 to 100.0
    match_status = Column(String(40), nullable=False, default="pending")
    human_corrected = Column(Boolean, nullable=False, default=False)

    # Relationships
    inquiry = relationship("Inquiry", back_populates="extracted_items")
    matched_product = relationship("Product", back_populates="matched_inquiry_items")


class Quotation(TimestampMixin, Base):
    """Commercial quotation header with deterministic pricing totals."""

    __tablename__ = "quotations"

    id = Column(Integer, primary_key=True, index=True)
    company_id = Column(Integer, ForeignKey("companies.id", ondelete="CASCADE"), nullable=False, index=True)
    customer_id = Column(Integer, ForeignKey("customers.id", ondelete="SET NULL"), nullable=True, index=True)
    inquiry_id = Column(Integer, ForeignKey("inquiries.id", ondelete="SET NULL"), nullable=True, index=True)
    quotation_number = Column(String(60), nullable=False, unique=True, index=True)
    status = Column(String(40), nullable=False, default="draft", index=True)
    # Valid statuses: draft, pending_approval, approved, rejected, revised
    subtotal = Column(Numeric(14, 2), nullable=False, default=Decimal("0.00"))
    discount_percent = Column(Numeric(5, 2), nullable=False, default=Decimal("0.00"))
    discount_amount = Column(Numeric(14, 2), nullable=False, default=Decimal("0.00"))
    taxable_amount = Column(Numeric(14, 2), nullable=False, default=Decimal("0.00"))
    gst_amount = Column(Numeric(14, 2), nullable=False, default=Decimal("0.00"))
    additional_charges = Column(Numeric(14, 2), nullable=False, default=Decimal("0.00"))
    grand_total = Column(Numeric(14, 2), nullable=False, default=Decimal("0.00"))
    currency = Column(String(10), nullable=False, default="INR")
    valid_until = Column(Date, nullable=True)
    terms_and_conditions = Column(Text, nullable=True)
    notes = Column(Text, nullable=True)
    pdf_path = Column(String(500), nullable=True)
    version = Column(Integer, nullable=False, default=1)
    created_by_id = Column(Integer, ForeignKey("users.id", ondelete="SET NULL"), nullable=True)
    is_demo = Column(Boolean, nullable=False, default=False)

    # Relationships
    company = relationship("Company", back_populates="quotations")
    customer = relationship("Customer", back_populates="quotations")
    inquiry = relationship("Inquiry", back_populates="quotations")
    created_by = relationship("User", back_populates="created_quotations")
    items = relationship(
        "QuotationItem",
        back_populates="quotation",
        cascade="all, delete-orphan",
        order_by="QuotationItem.line_number",
    )
    approval_records = relationship(
        "ApprovalRecord",
        back_populates="quotation",
        cascade="all, delete-orphan",
        order_by="ApprovalRecord.decided_at.desc()",
    )


class QuotationItem(TimestampMixin, Base):
    """Line item inside a quotation calculated using deterministic Python logic."""

    __tablename__ = "quotation_items"

    id = Column(Integer, primary_key=True, index=True)
    quotation_id = Column(Integer, ForeignKey("quotations.id", ondelete="CASCADE"), nullable=False, index=True)
    product_id = Column(Integer, ForeignKey("products.id", ondelete="SET NULL"), nullable=True, index=True)
    line_number = Column(Integer, nullable=False)
    sku = Column(String(80), nullable=True)
    product_name = Column(String(250), nullable=False)
    description = Column(Text, nullable=True)
    unit = Column(String(40), nullable=False, default="Nos")
    quantity = Column(Numeric(12, 3), nullable=False)
    unit_price = Column(Numeric(12, 2), nullable=False)
    discount_percent = Column(Numeric(5, 2), nullable=False, default=Decimal("0.00"))
    discount_amount = Column(Numeric(14, 2), nullable=False, default=Decimal("0.00"))
    taxable_amount = Column(Numeric(14, 2), nullable=False, default=Decimal("0.00"))
    gst_rate = Column(Numeric(5, 2), nullable=False, default=Decimal("18.00"))
    gst_amount = Column(Numeric(14, 2), nullable=False, default=Decimal("0.00"))
    line_total = Column(Numeric(14, 2), nullable=False, default=Decimal("0.00"))

    # Relationships
    quotation = relationship("Quotation", back_populates="items")
    product = relationship("Product", back_populates="quotation_items")


class ApprovalRecord(Base):
    """Immutable human-in-the-loop review decision for a quotation."""

    __tablename__ = "approval_records"

    id = Column(Integer, primary_key=True, index=True)
    quotation_id = Column(Integer, ForeignKey("quotations.id", ondelete="CASCADE"), nullable=False, index=True)
    reviewer_id = Column(Integer, ForeignKey("users.id", ondelete="SET NULL"), nullable=True, index=True)
    decision = Column(String(40), nullable=False)  # approved, rejected, requested_changes
    comments = Column(Text, nullable=True)
    decided_at = Column(DateTime(timezone=True), nullable=False, default=utc_now)

    # Relationships
    quotation = relationship("Quotation", back_populates="approval_records")
    reviewer = relationship("User", back_populates="approval_records")


class AuditLog(Base):
    """Append-only audit trail recording key user and system actions."""

    __tablename__ = "audit_logs"

    id = Column(Integer, primary_key=True, index=True)
    company_id = Column(Integer, ForeignKey("companies.id", ondelete="SET NULL"), nullable=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id", ondelete="SET NULL"), nullable=True, index=True)
    action = Column(String(100), nullable=False, index=True)
    entity_type = Column(String(80), nullable=False, index=True)
    entity_id = Column(String(80), nullable=True)
    details = Column(Text, nullable=True)
    ip_address = Column(String(64), nullable=True)
    created_at = Column(DateTime(timezone=True), nullable=False, default=utc_now, index=True)

    # Relationships
    company = relationship("Company", back_populates="audit_logs")
    user = relationship("User", back_populates="audit_logs")
