"""Pydantic schemas for request validation and API response serialization."""

from __future__ import annotations

from datetime import date, datetime
from typing import Dict, List, Optional

from pydantic import BaseModel, ConfigDict, Field


class HealthResponse(BaseModel):
    status: str
    app_name: str
    version: str
    environment: str
    database_connected: bool
    database_dialect: str
    ai_mode: str
    llm_configured: bool
    demo_mode_enabled: bool
    timestamp: datetime


class CompanyOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    name: str
    address: Optional[str] = None
    city: Optional[str] = None
    state: Optional[str] = None
    country: str
    gstin: Optional[str] = None
    email: Optional[str] = None
    phone: Optional[str] = None
    website: Optional[str] = None
    default_currency: str
    default_payment_terms: Optional[str] = None
    default_validity_days: int
    is_demo: bool


class UserOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    company_id: int
    email: str
    full_name: str
    role: str
    is_active: bool
    is_demo: bool
    created_at: datetime


class UserProfileResponse(BaseModel):
    user: UserOut
    company: CompanyOut


class LoginRequest(BaseModel):
    email: str = Field(..., min_length=3, max_length=255)
    password: str = Field(..., min_length=1, max_length=200)


class RegisterRequest(BaseModel):
    full_name: str = Field(..., min_length=2, max_length=150)
    email: str = Field(..., min_length=5, max_length=255)
    password: str = Field(..., min_length=8, max_length=200)
    company_name: Optional[str] = Field(default=None, max_length=200)


class TokenResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"
    expires_in_minutes: int
    user: UserOut
    company: CompanyOut


class AuditLogOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    action: str
    entity_type: str
    entity_id: Optional[str] = None
    details: Optional[str] = None
    actor_name: Optional[str] = None
    created_at: datetime


class MonthlyVolumePoint(BaseModel):
    month: str
    count: int
    total_value: float


class DashboardSummaryResponse(BaseModel):
    total_quotations: int
    draft_quotations: int
    pending_approvals: int
    approved_quotations: int
    rejected_quotations: int
    estimated_quotation_value: float
    currency: str
    total_products: int
    total_customers: int
    total_inquiries: int
    avg_processing_time_seconds: Optional[float] = None
    status_breakdown: Dict[str, int]
    monthly_volume: List[MonthlyVolumePoint]
    table_counts: Dict[str, int]
    recent_activity: List[AuditLogOut]


class RoadmapPhase(BaseModel):
    phase: int
    title: str
    status: str  # completed, next, planned
    description: str


class RoadmapResponse(BaseModel):
    current_phase: int
    phases: List[RoadmapPhase]


# ---------------------------------------------------------------------------
# Phase 2: Product Catalog, Customers & Demo Data Schemas
# ---------------------------------------------------------------------------

VALID_AVAILABILITY_STATUSES = {"in_stock", "low_stock", "made_to_order", "out_of_stock"}


class ProductBase(BaseModel):
    sku: str = Field(..., min_length=2, max_length=80)
    name: str = Field(..., min_length=2, max_length=250)
    category: str = Field(..., min_length=2, max_length=120)
    specifications: Optional[str] = Field(default=None, max_length=2000)
    unit: str = Field(default="Nos", min_length=1, max_length=40)
    unit_price: float = Field(..., ge=0.0)
    gst_rate: float = Field(default=18.0, ge=0.0, le=100.0)
    availability_status: str = Field(default="in_stock", max_length=40)
    lead_time_days: Optional[int] = Field(default=3, ge=0, le=365)


class ProductCreate(ProductBase):
    pass


class ProductUpdate(BaseModel):
    sku: Optional[str] = Field(default=None, min_length=2, max_length=80)
    name: Optional[str] = Field(default=None, min_length=2, max_length=250)
    category: Optional[str] = Field(default=None, min_length=2, max_length=120)
    specifications: Optional[str] = Field(default=None, max_length=2000)
    unit: Optional[str] = Field(default=None, min_length=1, max_length=40)
    unit_price: Optional[float] = Field(default=None, ge=0.0)
    gst_rate: Optional[float] = Field(default=None, ge=0.0, le=100.0)
    availability_status: Optional[str] = Field(default=None, max_length=40)
    lead_time_days: Optional[int] = Field(default=None, ge=0, le=365)
    is_active: Optional[bool] = None


class ProductOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    company_id: int
    sku: str
    name: str
    category: str
    specifications: Optional[str] = None
    unit: str
    unit_price: float
    gst_rate: float
    availability_status: str
    lead_time_days: Optional[int] = None
    is_active: bool
    is_demo: bool
    created_at: datetime
    updated_at: datetime


# ---------------------------------------------------------------------------
# Phase 4: AI Requirement Extraction & Product Matching Schemas
# ---------------------------------------------------------------------------

class CandidateMatchOut(BaseModel):
    product_id: int
    sku: str
    name: str
    category: str
    unit: str
    unit_price: float
    gst_rate: float
    availability_status: str
    confidence: float


class ExtractedItemOut(BaseModel):
    id: int
    inquiry_id: int
    line_number: int
    product_name: str
    specifications: Optional[str] = None
    quantity: float
    unit: Optional[str] = None
    notes: Optional[str] = None
    matched_product_id: Optional[int] = None
    matched_sku: Optional[str] = None
    matched_product_name: Optional[str] = None
    matched_unit_price: Optional[float] = None
    matched_gst_rate: Optional[float] = None
    matched_availability: Optional[str] = None
    match_confidence: Optional[float] = None
    match_status: str
    human_corrected: bool
    alternatives: List[CandidateMatchOut] = Field(default_factory=list)


class ExtractionRunResponse(BaseModel):
    inquiry: InquiryOut
    items: List[ExtractedItemOut]
    total_items: int
    high_confidence_count: int
    needs_review_count: int
    unmatched_count: int


class ExtractedItemUpdate(BaseModel):
    product_name: Optional[str] = Field(default=None, min_length=1, max_length=255)
    specifications: Optional[str] = Field(default=None, max_length=2000)
    quantity: Optional[float] = Field(default=None, gt=0.0)
    unit: Optional[str] = Field(default=None, max_length=40)
    notes: Optional[str] = Field(default=None, max_length=1000)
    matched_product_id: Optional[int] = None
    match_status: Optional[str] = Field(default=None, max_length=40)



class CsvImportResponse(BaseModel):
    created: int
    updated: int
    skipped: int
    errors: List[str]


class CustomerCreate(BaseModel):
    name: str = Field(..., min_length=2, max_length=200)
    contact_person: Optional[str] = Field(default=None, max_length=150)
    email: Optional[str] = Field(default=None, max_length=255)
    phone: Optional[str] = Field(default=None, max_length=50)
    billing_address: Optional[str] = Field(default=None, max_length=1000)
    shipping_address: Optional[str] = Field(default=None, max_length=1000)
    gstin: Optional[str] = Field(default=None, max_length=30)


class CustomerOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    company_id: int
    name: str
    contact_person: Optional[str] = None
    email: Optional[str] = None
    phone: Optional[str] = None
    billing_address: Optional[str] = None
    shipping_address: Optional[str] = None
    gstin: Optional[str] = None
    is_demo: bool
    created_at: datetime


class DemoLoadResponse(BaseModel):
    products_added: int
    customers_added: int
    inquiries_added: int
    message: str


# ---------------------------------------------------------------------------
# Phase 3: Customer Inquiry & Document Extraction Schemas
# ---------------------------------------------------------------------------

class InquiryManualCreate(BaseModel):
    customer_id: Optional[int] = None
    raw_text: str = Field(..., min_length=5, max_length=50000)
    delivery_requirements: Optional[str] = Field(default=None, max_length=2000)
    installation_requirements: Optional[str] = Field(default=None, max_length=2000)
    additional_instructions: Optional[str] = Field(default=None, max_length=2000)


class InquiryUpdate(BaseModel):
    customer_id: Optional[int] = None
    raw_text: Optional[str] = Field(default=None, min_length=5, max_length=50000)
    delivery_requirements: Optional[str] = Field(default=None, max_length=2000)
    installation_requirements: Optional[str] = Field(default=None, max_length=2000)
    additional_instructions: Optional[str] = Field(default=None, max_length=2000)


class InquiryOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    company_id: int
    customer_id: Optional[int] = None
    customer_name: Optional[str] = None
    inquiry_number: str
    source_type: str
    original_filename: Optional[str] = None
    raw_text: Optional[str] = None
    delivery_requirements: Optional[str] = None
    installation_requirements: Optional[str] = None
    additional_instructions: Optional[str] = None
    status: str
    extraction_mode: str
    processing_time_ms: Optional[int] = None
    is_demo: bool
    created_at: datetime
    updated_at: datetime


# ---------------------------------------------------------------------------
# Phase 4: AI Requirement Extraction & Product Matching Schemas
# ---------------------------------------------------------------------------

class CandidateMatchOut(BaseModel):
    product_id: int
    sku: str
    name: str
    category: str
    unit: str
    unit_price: float
    gst_rate: float
    availability_status: str
    confidence: float


class ExtractedItemOut(BaseModel):
    id: int
    inquiry_id: int
    line_number: int
    product_name: str
    specifications: Optional[str] = None
    quantity: float
    unit: Optional[str] = None
    notes: Optional[str] = None
    matched_product_id: Optional[int] = None
    matched_sku: Optional[str] = None
    matched_product_name: Optional[str] = None
    matched_unit_price: Optional[float] = None
    matched_gst_rate: Optional[float] = None
    matched_availability: Optional[str] = None
    match_confidence: Optional[float] = None
    match_status: str
    human_corrected: bool
    alternatives: List[CandidateMatchOut] = Field(default_factory=list)


class ExtractionRunResponse(BaseModel):
    inquiry: InquiryOut
    items: List[ExtractedItemOut]
    total_items: int
    high_confidence_count: int
    needs_review_count: int
    unmatched_count: int


class ExtractedItemUpdate(BaseModel):
    product_name: Optional[str] = Field(default=None, min_length=1, max_length=255)
    specifications: Optional[str] = Field(default=None, max_length=2000)
    quantity: Optional[float] = Field(default=None, gt=0.0)
    unit: Optional[str] = Field(default=None, max_length=40)
    notes: Optional[str] = Field(default=None, max_length=1000)
    matched_product_id: Optional[int] = None
    match_status: Optional[str] = Field(default=None, max_length=40)





# ---------------------------------------------------------------------------
# Phase 5: Deterministic Pricing Engine & Quotation Schemas
# ---------------------------------------------------------------------------

class QuotationFromInquiryRequest(BaseModel):
    customer_id: Optional[int] = None
    discount_percent: float = Field(default=0.0, ge=0.0, le=100.0)
    additional_charges: float = Field(default=0.0, ge=0.0)
    validity_days: Optional[int] = Field(default=None, ge=1, le=365)
    terms_and_conditions: Optional[str] = Field(default=None, max_length=5000)
    notes: Optional[str] = Field(default=None, max_length=2000)


class QuotationLineRecalcInput(BaseModel):
    id: int
    quantity: float = Field(..., gt=0.0)
    discount_percent: float = Field(default=0.0, ge=0.0, le=100.0)


class QuotationRecalculateRequest(BaseModel):
    discount_percent: float = Field(default=0.0, ge=0.0, le=100.0)
    additional_charges: float = Field(default=0.0, ge=0.0)
    validity_days: Optional[int] = Field(default=None, ge=1, le=365)
    terms_and_conditions: Optional[str] = Field(default=None, max_length=5000)
    notes: Optional[str] = Field(default=None, max_length=2000)
    items: Optional[List[QuotationLineRecalcInput]] = None


class QuotationItemOut(BaseModel):
    id: int
    quotation_id: int
    product_id: Optional[int] = None
    line_number: int
    sku: Optional[str] = None
    product_name: str
    description: Optional[str] = None
    unit: str
    quantity: float
    unit_price: float
    discount_percent: float
    discount_amount: float
    taxable_amount: float
    gst_rate: float
    gst_amount: float
    line_total: float


class ApprovalRecordOut(BaseModel):
    id: int
    quotation_id: int
    reviewer_id: Optional[int] = None
    reviewer_name: Optional[str] = None
    decision: str
    comments: Optional[str] = None
    decided_at: datetime


class QuotationOut(BaseModel):
    id: int
    company_id: int
    customer_id: Optional[int] = None
    customer_name: Optional[str] = None
    inquiry_id: Optional[int] = None
    inquiry_number: Optional[str] = None
    quotation_number: str
    status: str
    subtotal: float
    discount_percent: float
    discount_amount: float
    taxable_amount: float
    gst_amount: float
    additional_charges: float
    grand_total: float
    currency: str
    valid_until: Optional[date] = None
    terms_and_conditions: Optional[str] = None
    notes: Optional[str] = None
    pdf_path: Optional[str] = None
    version: int
    is_demo: bool
    created_at: datetime
    updated_at: datetime
    items: List[QuotationItemOut] = Field(default_factory=list)
    approval_records: List[ApprovalRecordOut] = Field(default_factory=list)


class PricingPreviewLine(BaseModel):
    product_name: str
    unit: str = "Nos"
    quantity: float = Field(..., gt=0.0)
    unit_price: float = Field(..., ge=0.0)
    gst_rate: float = Field(default=18.0, ge=0.0, le=100.0)
    discount_percent: float = Field(default=0.0, ge=0.0, le=100.0)


class PricingPreviewRequest(BaseModel):
    lines: List[PricingPreviewLine] = Field(..., min_length=1)
    discount_percent: float = Field(default=0.0, ge=0.0, le=100.0)
    additional_charges: float = Field(default=0.0, ge=0.0)


# ---------------------------------------------------------------------------
# Phase 7: Human Approval Workflow Schemas
# ---------------------------------------------------------------------------

class ApprovalDecisionRequest(BaseModel):
    decision: str = Field(..., pattern="^(approved|rejected|requested_changes)$")
    comments: Optional[str] = Field(default=None, max_length=2000)


# ---------------------------------------------------------------------------
# Phase 8: Analytics & Evaluation Metrics Schemas
# ---------------------------------------------------------------------------

class ProductDemandPoint(BaseModel):
    sku: Optional[str] = None
    product_name: str
    total_quantity: float
    total_value: float
    quote_count: int


class EvaluationMetricsOut(BaseModel):
    total_inquiries: int
    total_extracted_items: int
    high_confidence_rate_percent: Optional[float] = None
    human_correction_rate_percent: Optional[float] = None
    unmatched_rate_percent: Optional[float] = None
    avg_processing_time_seconds: Optional[float] = None


class AnalyticsOverviewResponse(BaseModel):
    monthly_volume: List[MonthlyVolumePoint]
    approval_status_counts: Dict[str, int]
    top_product_demand: List[ProductDemandPoint]
    evaluation: EvaluationMetricsOut
