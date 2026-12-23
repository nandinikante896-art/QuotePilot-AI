"""
Product Catalog, Customer, CSV Import/Export, and Demo Data services.
"""

from __future__ import annotations

import csv
import io
from decimal import Decimal, InvalidOperation
from typing import Dict, List, Optional, Tuple

from sqlalchemy import or_
from sqlalchemy.orm import Session

from models import orm
from models.schemas import (
    CsvImportResponse,
    CustomerCreate,
    DemoLoadResponse,
    ProductCreate,
    ProductUpdate,
    VALID_AVAILABILITY_STATUSES,
)
from sample_data.demo_data import DEMO_CUSTOMERS, DEMO_INQUIRY_TEXTS, DEMO_PRODUCTS
from services.audit_service import record_audit_event

CSV_HEADERS = [
    "sku",
    "name",
    "category",
    "specifications",
    "unit",
    "unit_price",
    "gst_rate",
    "availability_status",
    "lead_time_days",
]


def _normalize_status(status_value: Optional[str]) -> str:
    cleaned = (status_value or "in_stock").strip().lower().replace(" ", "_")
    if cleaned not in VALID_AVAILABILITY_STATUSES:
        raise ValueError(
            f"Invalid availability_status '{status_value}'. "
            f"Allowed: {', '.join(sorted(VALID_AVAILABILITY_STATUSES))}"
        )
    return cleaned


def _to_decimal(value: object, field_name: str) -> Decimal:
    try:
        dec = Decimal(str(value).strip())
    except (InvalidOperation, ValueError):
        raise ValueError(f"Invalid numeric value for {field_name}: {value!r}")
    return dec


def list_products(
    db: Session,
    company_id: int,
    *,
    search: Optional[str] = None,
    category: Optional[str] = None,
    availability_status: Optional[str] = None,
    include_inactive: bool = False,
) -> List[orm.Product]:
    """Return filtered products for a company, ordered by category and name."""
    query = db.query(orm.Product).filter(orm.Product.company_id == company_id)
    if not include_inactive:
        query = query.filter(orm.Product.is_active.is_(True))
    if category and category != "All":
        query = query.filter(orm.Product.category == category)
    if availability_status and availability_status != "All":
        query = query.filter(orm.Product.availability_status == availability_status)
    if search and search.strip():
        term = f"%{search.strip()}%"
        query = query.filter(
            or_(
                orm.Product.sku.ilike(term),
                orm.Product.name.ilike(term),
                orm.Product.specifications.ilike(term),
                orm.Product.category.ilike(term),
            )
        )
    return query.order_by(orm.Product.category.asc(), orm.Product.name.asc()).all()


def list_categories(db: Session, company_id: int) -> List[str]:
    """Return distinct active product categories for a company."""
    rows = (
        db.query(orm.Product.category)
        .filter(orm.Product.company_id == company_id, orm.Product.is_active.is_(True))
        .distinct()
        .order_by(orm.Product.category.asc())
        .all()
    )
    return [row[0] for row in rows if row[0]]


def create_product(
    db: Session,
    company_id: int,
    user_id: int,
    payload: ProductCreate,
) -> orm.Product:
    """Create a new catalog product after validating SKU uniqueness and fields."""
    sku = payload.sku.strip().upper()
    existing = (
        db.query(orm.Product)
        .filter(orm.Product.company_id == company_id, orm.Product.sku == sku)
        .first()
    )
    if existing:
        raise ValueError(f"A product with SKU '{sku}' already exists in this workspace.")

    status_val = _normalize_status(payload.availability_status)
    product = orm.Product(
        company_id=company_id,
        sku=sku,
        name=payload.name.strip(),
        category=payload.category.strip(),
        specifications=(payload.specifications or "").strip() or None,
        unit=payload.unit.strip(),
        unit_price=_to_decimal(payload.unit_price, "unit_price").quantize(Decimal("0.01")),
        gst_rate=_to_decimal(payload.gst_rate, "gst_rate").quantize(Decimal("0.01")),
        availability_status=status_val,
        lead_time_days=payload.lead_time_days,
        is_active=True,
        is_demo=False,
    )
    db.add(product)
    db.flush()

    record_audit_event(
        db,
        action="PRODUCT_CREATED",
        entity_type="product",
        entity_id=str(product.id),
        company_id=company_id,
        user_id=user_id,
        details=f"Added product {product.sku} - {product.name}.",
        commit=False,
    )
    db.commit()
    db.refresh(product)
    return product


def update_product(
    db: Session,
    company_id: int,
    user_id: int,
    product_id: int,
    payload: ProductUpdate,
) -> Optional[orm.Product]:
    """Update an existing product belonging to the user's company."""
    product = (
        db.query(orm.Product)
        .filter(orm.Product.id == product_id, orm.Product.company_id == company_id)
        .first()
    )
    if not product:
        return None

    updates = payload.model_dump(exclude_unset=True)
    if "sku" in updates and updates["sku"] is not None:
        new_sku = updates["sku"].strip().upper()
        conflict = (
            db.query(orm.Product)
            .filter(
                orm.Product.company_id == company_id,
                orm.Product.sku == new_sku,
                orm.Product.id != product_id,
            )
            .first()
        )
        if conflict:
            raise ValueError(f"Another product already uses SKU '{new_sku}'.")
        product.sku = new_sku

    if "name" in updates and updates["name"] is not None:
        product.name = updates["name"].strip()
    if "category" in updates and updates["category"] is not None:
        product.category = updates["category"].strip()
    if "specifications" in updates:
        product.specifications = (updates["specifications"] or "").strip() or None
    if "unit" in updates and updates["unit"] is not None:
        product.unit = updates["unit"].strip()
    if "unit_price" in updates and updates["unit_price"] is not None:
        product.unit_price = _to_decimal(updates["unit_price"], "unit_price").quantize(Decimal("0.01"))
    if "gst_rate" in updates and updates["gst_rate"] is not None:
        product.gst_rate = _to_decimal(updates["gst_rate"], "gst_rate").quantize(Decimal("0.01"))
    if "availability_status" in updates and updates["availability_status"] is not None:
        product.availability_status = _normalize_status(updates["availability_status"])
    if "lead_time_days" in updates:
        product.lead_time_days = updates["lead_time_days"]
    if "is_active" in updates and updates["is_active"] is not None:
        product.is_active = bool(updates["is_active"])

    record_audit_event(
        db,
        action="PRODUCT_UPDATED",
        entity_type="product",
        entity_id=str(product.id),
        company_id=company_id,
        user_id=user_id,
        details=f"Updated product {product.sku} - {product.name}.",
        commit=False,
    )
    db.commit()
    db.refresh(product)
    return product


def delete_product(
    db: Session,
    company_id: int,
    user_id: int,
    product_id: int,
) -> bool:
    """Delete a product from the company's catalog."""
    product = (
        db.query(orm.Product)
        .filter(orm.Product.id == product_id, orm.Product.company_id == company_id)
        .first()
    )
    if not product:
        return False

    sku_label = f"{product.sku} - {product.name}"
    db.delete(product)
    record_audit_event(
        db,
        action="PRODUCT_DELETED",
        entity_type="product",
        entity_id=str(product_id),
        company_id=company_id,
        user_id=user_id,
        details=f"Deleted product {sku_label}.",
        commit=False,
    )
    db.commit()
    return True


def export_products_csv(db: Session, company_id: int) -> str:
    """Serialize all active products of a company into CSV text."""
    products = list_products(db, company_id, include_inactive=False)
    buffer = io.StringIO()
    writer = csv.DictWriter(buffer, fieldnames=CSV_HEADERS)
    writer.writeheader()
    for p in products:
        writer.writerow(
            {
                "sku": p.sku,
                "name": p.name,
                "category": p.category,
                "specifications": p.specifications or "",
                "unit": p.unit,
                "unit_price": f"{Decimal(str(p.unit_price)):.2f}",
                "gst_rate": f"{Decimal(str(p.gst_rate)):.2f}",
                "availability_status": p.availability_status,
                "lead_time_days": p.lead_time_days if p.lead_time_days is not None else "",
            }
        )
    return buffer.getvalue()


def import_products_csv(
    db: Session,
    company_id: int,
    user_id: int,
    csv_text: str,
    *,
    update_existing: bool = True,
) -> CsvImportResponse:
    """Import products from CSV text with row-level validation and upsert support."""
    reader = csv.DictReader(io.StringIO(csv_text))
    if not reader.fieldnames:
        raise ValueError("CSV file is empty or missing headers.")

    normalized_headers = {h.strip().lower() for h in reader.fieldnames if h}
    required_cols = {"sku", "name", "category", "unit_price"}
    missing = required_cols - normalized_headers
    if missing:
        raise ValueError(f"CSV missing required columns: {', '.join(sorted(missing))}")

    created = 0
    updated = 0
    skipped = 0
    errors: List[str] = []

    for row_idx, raw_row in enumerate(reader, start=2):
        row = {
            (k.strip().lower() if k else ""): (v.strip() if isinstance(v, str) else "")
            for k, v in raw_row.items()
        }
        sku = row.get("sku", "").upper()
        name = row.get("name", "")
        category = row.get("category", "")

        if not sku or not name or not category:
            skipped += 1
            errors.append(f"Row {row_idx}: missing required sku, name, or category.")
            continue

        try:
            unit_price = _to_decimal(row.get("unit_price", ""), "unit_price").quantize(Decimal("0.01"))
            if unit_price < 0:
                raise ValueError("unit_price cannot be negative.")
            gst_raw = row.get("gst_rate", "") or "18.00"
            gst_rate = _to_decimal(gst_raw, "gst_rate").quantize(Decimal("0.01"))
            if gst_rate < 0 or gst_rate > 100:
                raise ValueError("gst_rate must be between 0 and 100.")
            availability = _normalize_status(row.get("availability_status", "") or "in_stock")
            lead_raw = row.get("lead_time_days", "")
            lead_time = int(lead_raw) if lead_raw else 3
            if lead_time < 0:
                raise ValueError("lead_time_days cannot be negative.")
        except ValueError as exc:
            skipped += 1
            errors.append(f"Row {row_idx} ({sku}): {exc}")
            continue

        unit = row.get("unit", "") or "Nos"
        specs = row.get("specifications", "") or None

        existing = (
            db.query(orm.Product)
            .filter(orm.Product.company_id == company_id, orm.Product.sku == sku)
            .first()
        )
        if existing:
            if not update_existing:
                skipped += 1
                continue
            existing.name = name
            existing.category = category
            existing.specifications = specs
            existing.unit = unit
            existing.unit_price = unit_price
            existing.gst_rate = gst_rate
            existing.availability_status = availability
            existing.lead_time_days = lead_time
            existing.is_active = True
            updated += 1
        else:
            db.add(
                orm.Product(
                    company_id=company_id,
                    sku=sku,
                    name=name,
                    category=category,
                    specifications=specs,
                    unit=unit,
                    unit_price=unit_price,
                    gst_rate=gst_rate,
                    availability_status=availability,
                    lead_time_days=lead_time,
                    is_active=True,
                    is_demo=False,
                )
            )
            created += 1

    record_audit_event(
        db,
        action="PRODUCTS_IMPORTED_CSV",
        entity_type="product",
        company_id=company_id,
        user_id=user_id,
        details=f"CSV import completed: {created} created, {updated} updated, {skipped} skipped.",
        commit=False,
    )
    db.commit()

    return CsvImportResponse(created=created, updated=updated, skipped=skipped, errors=errors)


def list_customers(db: Session, company_id: int) -> List[orm.Customer]:
    """List all customer profiles for the given company."""
    return (
        db.query(orm.Customer)
        .filter(orm.Customer.company_id == company_id)
        .order_by(orm.Customer.name.asc())
        .all()
    )


def create_customer(
    db: Session,
    company_id: int,
    user_id: int,
    payload: CustomerCreate,
) -> orm.Customer:
    """Create a new B2B customer profile."""
    customer = orm.Customer(
        company_id=company_id,
        name=payload.name.strip(),
        contact_person=(payload.contact_person or "").strip() or None,
        email=(payload.email or "").strip() or None,
        phone=(payload.phone or "").strip() or None,
        billing_address=(payload.billing_address or "").strip() or None,
        shipping_address=(payload.shipping_address or "").strip() or None,
        gstin=(payload.gstin or "").strip().upper() or None,
        is_demo=False,
    )
    db.add(customer)
    db.flush()

    record_audit_event(
        db,
        action="CUSTOMER_CREATED",
        entity_type="customer",
        entity_id=str(customer.id),
        company_id=company_id,
        user_id=user_id,
        details=f"Added customer profile: {customer.name}.",
        commit=False,
    )
    db.commit()
    db.refresh(customer)
    return customer


def load_demo_dataset(
    db: Session,
    company_id: int,
    user_id: int,
) -> DemoLoadResponse:
    """Idempotently load 30 fictional electrical/MEP products, 5 customers, and 4 sample inquiries."""
    products_added = 0
    for item in DEMO_PRODUCTS:
        sku = item["sku"]
        exists = (
            db.query(orm.Product)
            .filter(orm.Product.company_id == company_id, orm.Product.sku == sku)
            .first()
        )
        if not exists:
            db.add(
                orm.Product(
                    company_id=company_id,
                    sku=sku,
                    name=item["name"],
                    category=item["category"],
                    specifications=item["specifications"],
                    unit=item["unit"],
                    unit_price=Decimal(item["unit_price"]),
                    gst_rate=Decimal(item["gst_rate"]),
                    availability_status=item["availability_status"],
                    lead_time_days=item["lead_time_days"],
                    is_active=True,
                    is_demo=True,
                )
            )
            products_added += 1

    customers_added = 0
    customer_map: Dict[str, orm.Customer] = {}
    for cust in DEMO_CUSTOMERS:
        existing_cust = (
            db.query(orm.Customer)
            .filter(orm.Customer.company_id == company_id, orm.Customer.name == cust["name"])
            .first()
        )
        if existing_cust:
            customer_map[cust["name"]] = existing_cust
        else:
            new_cust = orm.Customer(
                company_id=company_id,
                name=cust["name"],
                contact_person=cust["contact_person"],
                email=cust["email"],
                phone=cust["phone"],
                billing_address=cust["billing_address"],
                shipping_address=cust["shipping_address"],
                gstin=cust["gstin"],
                is_demo=True,
            )
            db.add(new_cust)
            db.flush()
            customer_map[cust["name"]] = new_cust
            customers_added += 1

    inquiries_added = 0
    for idx, inq in enumerate(DEMO_INQUIRY_TEXTS, start=1):
        inq_num = f"DEMO-INQ-{company_id}-{idx:03d}"
        exists = (
            db.query(orm.Inquiry)
            .filter(orm.Inquiry.inquiry_number == inq_num)
            .first()
        )
        if not exists:
            cust_obj = customer_map.get(inq["customer_name"])
            db.add(
                orm.Inquiry(
                    company_id=company_id,
                    customer_id=cust_obj.id if cust_obj else None,
                    inquiry_number=inq_num,
                    source_type="txt",
                    original_filename=inq["filename"],
                    raw_text=inq["text"],
                    status="received",
                    extraction_mode="demo_rule_based",
                    created_by_id=user_id,
                    is_demo=True,
                )
            )
            inquiries_added += 1

    record_audit_event(
        db,
        action="DEMO_DATASET_LOADED",
        entity_type="company",
        entity_id=str(company_id),
        company_id=company_id,
        user_id=user_id,
        details=(
            f"Loaded fictional demo dataset: {products_added} products, "
            f"{customers_added} customers, {inquiries_added} sample inquiries."
        ),
        commit=False,
    )
    db.commit()

    return DemoLoadResponse(
        products_added=products_added,
        customers_added=customers_added,
        inquiries_added=inquiries_added,
        message=(
            f"Loaded {products_added} fictional products, {customers_added} demo customers, "
            f"and {inquiries_added} sample inquiries."
        ),
    )
