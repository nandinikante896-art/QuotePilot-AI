"""Service layer for AI/demo requirement extraction and catalog product matching."""

from __future__ import annotations

import time
from decimal import Decimal
from typing import List, Optional

from sqlalchemy.orm import Session, joinedload

from ai_engine.extractor import extract_requirements
from ai_engine.matcher import match_item_to_catalog
from models import orm
from models.schemas import (
    CandidateMatchOut,
    ExtractedItemOut,
    ExtractedItemUpdate,
    ExtractionRunResponse,
)
from services.audit_service import record_audit_event
from services.inquiry_service import get_inquiry


def _build_item_out(
    item: orm.ExtractedInquiryItem,
    catalog_products: List[orm.Product],
) -> ExtractedItemOut:
    """Serialize an ExtractedInquiryItem along with top alternative catalog matches."""
    outcome = match_item_to_catalog(
        item.product_name,
        item.specifications,
        catalog_products,
        top_n=4,
    )
    alternatives = [
        CandidateMatchOut(
            product_id=c.product_id,
            sku=c.sku,
            name=c.name,
            category=c.category,
            unit=c.unit,
            unit_price=c.unit_price,
            gst_rate=c.gst_rate,
            availability_status=c.availability_status,
            confidence=c.confidence,
        )
        for c in outcome.alternatives
    ]

    matched_prod = item.matched_product
    return ExtractedItemOut(
        id=item.id,
        inquiry_id=item.inquiry_id,
        line_number=item.line_number,
        product_name=item.product_name,
        specifications=item.specifications,
        quantity=float(item.quantity),
        unit=item.unit,
        notes=item.notes,
        matched_product_id=item.matched_product_id,
        matched_sku=matched_prod.sku if matched_prod else None,
        matched_product_name=matched_prod.name if matched_prod else None,
        matched_unit_price=float(matched_prod.unit_price) if matched_prod else None,
        matched_gst_rate=float(matched_prod.gst_rate) if matched_prod else None,
        matched_availability=matched_prod.availability_status if matched_prod else None,
        match_confidence=item.match_confidence,
        match_status=item.match_status,
        human_corrected=item.human_corrected,
        alternatives=alternatives,
    )


def _summarize_response(
    db: Session,
    company_id: int,
    inquiry_id: int,
    items_out: List[ExtractedItemOut],
) -> ExtractionRunResponse:
    inq_out = get_inquiry(db, company_id, inquiry_id)
    assert inq_out is not None
    high_cnt = sum(1 for i in items_out if i.match_status in {"high_confidence", "confirmed"})
    review_cnt = sum(1 for i in items_out if i.match_status == "needs_review")
    unmatched_cnt = sum(1 for i in items_out if i.match_status in {"unmatched", "rejected"})

    return ExtractionRunResponse(
        inquiry=inq_out,
        items=items_out,
        total_items=len(items_out),
        high_confidence_count=high_cnt,
        needs_review_count=review_cnt,
        unmatched_count=unmatched_cnt,
    )


def run_extraction_and_matching(
    db: Session,
    *,
    company_id: int,
    user_id: int,
    inquiry_id: int,
) -> Optional[ExtractionRunResponse]:
    """Extract structured items from an inquiry and match against the company catalog."""
    inquiry = (
        db.query(orm.Inquiry)
        .filter(orm.Inquiry.id == inquiry_id, orm.Inquiry.company_id == company_id)
        .first()
    )
    if not inquiry:
        return None
    if not inquiry.raw_text or not inquiry.raw_text.strip():
        raise ValueError("Inquiry has no text to extract from.")

    start_ns = time.perf_counter_ns()
    extraction = extract_requirements(inquiry.raw_text)

    catalog_products = (
        db.query(orm.Product)
        .filter(orm.Product.company_id == company_id, orm.Product.is_active.is_(True))
        .all()
    )

    # Replace previous extracted items on re-run
    db.query(orm.ExtractedInquiryItem).filter(
        orm.ExtractedInquiryItem.inquiry_id == inquiry.id
    ).delete()

    created_items: List[orm.ExtractedInquiryItem] = []
    for idx, line in enumerate(extraction.items, start=1):
        match = match_item_to_catalog(line.product_name, line.specifications, catalog_products)
        # Never auto-select low-confidence (<75%) matches; only link high_confidence
        auto_product_id = match.best_product_id if match.match_status == "high_confidence" else None

        db_item = orm.ExtractedInquiryItem(
            inquiry_id=inquiry.id,
            line_number=idx,
            product_name=line.product_name,
            specifications=line.specifications,
            quantity=line.quantity.quantize(Decimal("0.001")),
            unit=line.unit,
            notes=line.notes,
            matched_product_id=auto_product_id,
            match_confidence=match.best_confidence,
            match_status=match.match_status,
            human_corrected=False,
        )
        db.add(db_item)
        created_items.append(db_item)

    if extraction.delivery_requirements and not inquiry.delivery_requirements:
        inquiry.delivery_requirements = extraction.delivery_requirements
    if extraction.installation_requirements and not inquiry.installation_requirements:
        inquiry.installation_requirements = extraction.installation_requirements
    if extraction.additional_instructions and not inquiry.additional_instructions:
        inquiry.additional_instructions = extraction.additional_instructions

    elapsed_ms = max(1, int((time.perf_counter_ns() - start_ns) / 1_000_000))
    inquiry.extraction_mode = extraction.mode
    inquiry.processing_time_ms = elapsed_ms
    inquiry.status = "matched" if created_items else "extracted"

    record_audit_event(
        db,
        action="INQUIRY_EXTRACTED_AND_MATCHED",
        entity_type="inquiry",
        entity_id=str(inquiry.id),
        company_id=company_id,
        user_id=user_id,
        details=(
            f"Extracted {len(created_items)} items for {inquiry.inquiry_number} "
            f"using {extraction.mode} mode ({elapsed_ms} ms)."
        ),
        commit=False,
    )
    db.commit()

    return get_extracted_items(db, company_id=company_id, inquiry_id=inquiry.id)


def get_extracted_items(
    db: Session,
    *,
    company_id: int,
    inquiry_id: int,
) -> Optional[ExtractionRunResponse]:
    """Return extracted items and live alternative catalog matches for an inquiry."""
    inquiry = (
        db.query(orm.Inquiry)
        .filter(orm.Inquiry.id == inquiry_id, orm.Inquiry.company_id == company_id)
        .first()
    )
    if not inquiry:
        return None

    items = (
        db.query(orm.ExtractedInquiryItem)
        .options(joinedload(orm.ExtractedInquiryItem.matched_product))
        .filter(orm.ExtractedInquiryItem.inquiry_id == inquiry.id)
        .order_by(orm.ExtractedInquiryItem.line_number.asc())
        .all()
    )
    catalog_products = (
        db.query(orm.Product)
        .filter(orm.Product.company_id == company_id, orm.Product.is_active.is_(True))
        .all()
    )
    items_out = [_build_item_out(item, catalog_products) for item in items]
    return _summarize_response(db, company_id, inquiry.id, items_out)


def update_extracted_item(
    db: Session,
    *,
    company_id: int,
    user_id: int,
    inquiry_id: int,
    item_id: int,
    payload: ExtractedItemUpdate,
) -> Optional[ExtractedItemOut]:
    """Confirm or override an extracted item's match, quantity, unit, or specs."""
    item = (
        db.query(orm.ExtractedInquiryItem)
        .join(orm.Inquiry, orm.ExtractedInquiryItem.inquiry_id == orm.Inquiry.id)
        .filter(
            orm.ExtractedInquiryItem.id == item_id,
            orm.ExtractedInquiryItem.inquiry_id == inquiry_id,
            orm.Inquiry.company_id == company_id,
        )
        .first()
    )
    if not item:
        return None

    updates = payload.model_dump(exclude_unset=True)
    if "product_name" in updates and updates["product_name"] is not None:
        item.product_name = updates["product_name"].strip()
    if "specifications" in updates:
        item.specifications = (updates["specifications"] or "").strip() or None
    if "quantity" in updates and updates["quantity"] is not None:
        item.quantity = Decimal(str(updates["quantity"])).quantize(Decimal("0.001"))
    if "unit" in updates and updates["unit"] is not None:
        item.unit = updates["unit"].strip() or "Nos"
    if "notes" in updates:
        item.notes = (updates["notes"] or "").strip() or None

    if "matched_product_id" in updates:
        prod_id = updates["matched_product_id"]
        if prod_id is not None:
            prod = (
                db.query(orm.Product)
                .filter(orm.Product.id == prod_id, orm.Product.company_id == company_id)
                .first()
            )
            if not prod:
                raise ValueError("Selected catalog product not found in this workspace.")
            item.matched_product_id = prod.id
            item.match_status = updates.get("match_status") or "confirmed"
        else:
            item.matched_product_id = None
            item.match_status = updates.get("match_status") or "unmatched"
    elif "match_status" in updates and updates["match_status"]:
        item.match_status = updates["match_status"]

    item.human_corrected = True

    record_audit_event(
        db,
        action="EXTRACTED_ITEM_REVIEWED",
        entity_type="extracted_inquiry_item",
        entity_id=str(item.id),
        company_id=company_id,
        user_id=user_id,
        details=f"Human reviewed/confirmed item #{item.line_number} ({item.product_name}) -> status '{item.match_status}'.",
        commit=False,
    )
    db.commit()
    db.refresh(item)

    catalog_products = (
        db.query(orm.Product)
        .filter(orm.Product.company_id == company_id, orm.Product.is_active.is_(True))
        .all()
    )
    return _build_item_out(item, catalog_products)
