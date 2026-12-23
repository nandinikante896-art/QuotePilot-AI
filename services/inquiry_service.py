"""Service layer for customer inquiry upload, manual entry, and text inspection."""

from __future__ import annotations

import time
import uuid
from datetime import datetime, timezone
from typing import List, Optional

from sqlalchemy.orm import Session, joinedload

from backend.config import settings
from document_processing.extractor import (
    extract_inquiry_text,
    save_uploaded_file_safely,
)
from models import orm
from models.schemas import InquiryManualCreate, InquiryOut, InquiryUpdate
from services.audit_service import record_audit_event


def _generate_inquiry_number() -> str:
    stamp = datetime.now(timezone.utc).strftime("%Y%m%d")
    suffix = uuid.uuid4().hex[:6].upper()
    return f"INQ-{stamp}-{suffix}"


def _to_inquiry_out(inq: orm.Inquiry) -> InquiryOut:
    return InquiryOut(
        id=inq.id,
        company_id=inq.company_id,
        customer_id=inq.customer_id,
        customer_name=inq.customer.name if inq.customer else None,
        inquiry_number=inq.inquiry_number,
        source_type=inq.source_type,
        original_filename=inq.original_filename,
        raw_text=inq.raw_text,
        delivery_requirements=inq.delivery_requirements,
        installation_requirements=inq.installation_requirements,
        additional_instructions=inq.additional_instructions,
        status=inq.status,
        extraction_mode=inq.extraction_mode,
        processing_time_ms=inq.processing_time_ms,
        is_demo=inq.is_demo,
        created_at=inq.created_at,
        updated_at=inq.updated_at,
    )


def _validate_customer_ownership(
    db: Session,
    company_id: int,
    customer_id: Optional[int],
) -> Optional[int]:
    if customer_id is None:
        return None
    cust = (
        db.query(orm.Customer)
        .filter(orm.Customer.id == customer_id, orm.Customer.company_id == company_id)
        .first()
    )
    if not cust:
        raise ValueError("Selected customer was not found in this workspace.")
    return cust.id


def list_inquiries(db: Session, company_id: int) -> List[InquiryOut]:
    """List inquiries for a company, newest first."""
    rows = (
        db.query(orm.Inquiry)
        .options(joinedload(orm.Inquiry.customer))
        .filter(orm.Inquiry.company_id == company_id)
        .order_by(orm.Inquiry.created_at.desc())
        .all()
    )
    return [_to_inquiry_out(r) for r in rows]


def get_inquiry(db: Session, company_id: int, inquiry_id: int) -> Optional[InquiryOut]:
    """Fetch a single inquiry belonging to the company."""
    row = (
        db.query(orm.Inquiry)
        .options(joinedload(orm.Inquiry.customer))
        .filter(orm.Inquiry.id == inquiry_id, orm.Inquiry.company_id == company_id)
        .first()
    )
    return _to_inquiry_out(row) if row else None


def create_inquiry_from_upload(
    db: Session,
    *,
    company_id: int,
    user_id: int,
    filename: str,
    raw_bytes: bytes,
    customer_id: Optional[int] = None,
) -> InquiryOut:
    """Validate, store privately, and extract text from an uploaded inquiry file."""
    valid_cust_id = _validate_customer_ownership(db, company_id, customer_id)

    start_ns = time.perf_counter_ns()
    source_type, extracted_text = extract_inquiry_text(
        filename=filename,
        raw_bytes=raw_bytes,
        max_size_mb=settings.max_upload_size_mb,
    )
    stored_path = save_uploaded_file_safely(
        upload_dir=settings.upload_dir,
        company_id=company_id,
        original_filename=filename,
        raw_bytes=raw_bytes,
    )
    elapsed_ms = max(1, int((time.perf_counter_ns() - start_ns) / 1_000_000))

    mode = "llm" if settings.is_llm_configured else "demo_rule_based"
    inquiry = orm.Inquiry(
        company_id=company_id,
        customer_id=valid_cust_id,
        inquiry_number=_generate_inquiry_number(),
        source_type=source_type,
        original_filename=filename,
        stored_filepath=stored_path,
        raw_text=extracted_text,
        status="received",
        extraction_mode=mode,
        processing_time_ms=elapsed_ms,
        created_by_id=user_id,
        is_demo=False,
    )
    db.add(inquiry)
    db.flush()

    record_audit_event(
        db,
        action="INQUIRY_UPLOADED",
        entity_type="inquiry",
        entity_id=str(inquiry.id),
        company_id=company_id,
        user_id=user_id,
        details=f"Uploaded {source_type.upper()} inquiry '{filename}' ({inquiry.inquiry_number}).",
        commit=False,
    )
    db.commit()

    return get_inquiry(db, company_id, inquiry.id)  # type: ignore[return-value]


def create_manual_inquiry(
    db: Session,
    *,
    company_id: int,
    user_id: int,
    payload: InquiryManualCreate,
) -> InquiryOut:
    """Create an inquiry from manually pasted or typed text."""
    valid_cust_id = _validate_customer_ownership(db, company_id, payload.customer_id)
    mode = "llm" if settings.is_llm_configured else "demo_rule_based"

    inquiry = orm.Inquiry(
        company_id=company_id,
        customer_id=valid_cust_id,
        inquiry_number=_generate_inquiry_number(),
        source_type="manual",
        raw_text=payload.raw_text.strip(),
        delivery_requirements=(payload.delivery_requirements or "").strip() or None,
        installation_requirements=(payload.installation_requirements or "").strip() or None,
        additional_instructions=(payload.additional_instructions or "").strip() or None,
        status="received",
        extraction_mode=mode,
        processing_time_ms=1,
        created_by_id=user_id,
        is_demo=False,
    )
    db.add(inquiry)
    db.flush()

    record_audit_event(
        db,
        action="INQUIRY_CREATED_MANUAL",
        entity_type="inquiry",
        entity_id=str(inquiry.id),
        company_id=company_id,
        user_id=user_id,
        details=f"Created manual inquiry {inquiry.inquiry_number}.",
        commit=False,
    )
    db.commit()

    return get_inquiry(db, company_id, inquiry.id)  # type: ignore[return-value]


def update_inquiry(
    db: Session,
    *,
    company_id: int,
    user_id: int,
    inquiry_id: int,
    payload: InquiryUpdate,
) -> Optional[InquiryOut]:
    """Allow human corrections to raw inquiry text and commercial instructions."""
    inquiry = (
        db.query(orm.Inquiry)
        .filter(orm.Inquiry.id == inquiry_id, orm.Inquiry.company_id == company_id)
        .first()
    )
    if not inquiry:
        return None

    updates = payload.model_dump(exclude_unset=True)
    if "customer_id" in updates:
        inquiry.customer_id = _validate_customer_ownership(db, company_id, updates["customer_id"])
    if "raw_text" in updates and updates["raw_text"] is not None:
        inquiry.raw_text = updates["raw_text"].strip()
    if "delivery_requirements" in updates:
        inquiry.delivery_requirements = (updates["delivery_requirements"] or "").strip() or None
    if "installation_requirements" in updates:
        inquiry.installation_requirements = (updates["installation_requirements"] or "").strip() or None
    if "additional_instructions" in updates:
        inquiry.additional_instructions = (updates["additional_instructions"] or "").strip() or None

    record_audit_event(
        db,
        action="INQUIRY_UPDATED",
        entity_type="inquiry",
        entity_id=str(inquiry.id),
        company_id=company_id,
        user_id=user_id,
        details=f"Updated inquiry text/instructions for {inquiry.inquiry_number}.",
        commit=False,
    )
    db.commit()

    return get_inquiry(db, company_id, inquiry.id)
