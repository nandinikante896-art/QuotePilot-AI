"""Product Catalog, Customer, CSV Import/Export, and Demo Data API endpoints."""

from __future__ import annotations

from typing import List, Optional

from fastapi import APIRouter, Depends, File, HTTPException, Query, UploadFile, status
from fastapi.responses import Response
from sqlalchemy.orm import Session

from backend.config import settings
from backend.deps import get_current_user
from database.session import get_db
from models.orm import User
from models.schemas import (
    CsvImportResponse,
    CustomerCreate,
    CustomerOut,
    DemoLoadResponse,
    ProductCreate,
    ProductOut,
    ProductUpdate,
)
from services import catalog_service

router = APIRouter(prefix="/api/v1", tags=["Catalog & Customers"])


@router.get("/catalog/products", response_model=List[ProductOut])
def get_products(
    search: Optional[str] = Query(default=None, max_length=150),
    category: Optional[str] = Query(default=None, max_length=120),
    availability_status: Optional[str] = Query(default=None, max_length=40),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> List[ProductOut]:
    """List active products for the authenticated user's company."""
    products = catalog_service.list_products(
        db,
        current_user.company_id,
        search=search,
        category=category,
        availability_status=availability_status,
    )
    return [ProductOut.model_validate(p) for p in products]


@router.get("/catalog/categories", response_model=List[str])
def get_categories(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> List[str]:
    """Return distinct active product categories."""
    return catalog_service.list_categories(db, current_user.company_id)


@router.get("/catalog/products/export")
def export_products_csv(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> Response:
    """Download the active product catalog as a CSV file."""
    csv_content = catalog_service.export_products_csv(db, current_user.company_id)
    return Response(
        content=csv_content,
        media_type="text/csv",
        headers={"Content-Disposition": 'attachment; filename="quotepilot_catalog.csv"'},
    )


@router.post("/catalog/products/import", response_model=CsvImportResponse)
async def import_products_csv(
    file: UploadFile = File(...),
    update_existing: bool = Query(default=True),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> CsvImportResponse:
    """Import or update products from a validated CSV upload."""
    filename = (file.filename or "").lower()
    if not filename.endswith(".csv"):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Only .csv files are supported for catalog import.",
        )

    max_bytes = settings.max_upload_size_mb * 1024 * 1024
    raw_bytes = await file.read()
    if len(raw_bytes) > max_bytes:
        raise HTTPException(
            status_code=status.HTTP_413_REQUEST_ENTITY_TOO_LARGE,
            detail=f"CSV file exceeds maximum allowed size of {settings.max_upload_size_mb} MB.",
        )

    try:
        csv_text = raw_bytes.decode("utf-8-sig")
    except UnicodeDecodeError:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="CSV file must be UTF-8 encoded.",
        )

    try:
        return catalog_service.import_products_csv(
            db,
            current_user.company_id,
            current_user.id,
            csv_text,
            update_existing=update_existing,
        )
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc))


@router.post("/catalog/products", response_model=ProductOut, status_code=status.HTTP_201_CREATED)
def create_product(
    payload: ProductCreate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> ProductOut:
    """Add a new product to the company's catalog."""
    try:
        product = catalog_service.create_product(
            db,
            current_user.company_id,
            current_user.id,
            payload,
        )
        return ProductOut.model_validate(product)
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc))


@router.put("/catalog/products/{product_id}", response_model=ProductOut)
def update_product(
    product_id: int,
    payload: ProductUpdate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> ProductOut:
    """Edit an existing product in the company's catalog."""
    try:
        updated = catalog_service.update_product(
            db,
            current_user.company_id,
            current_user.id,
            product_id,
            payload,
        )
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc))

    if not updated:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Product not found.")
    return ProductOut.model_validate(updated)


@router.delete("/catalog/products/{product_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_product(
    product_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> None:
    """Delete a product from the company's catalog."""
    deleted = catalog_service.delete_product(db, current_user.company_id, current_user.id, product_id)
    if not deleted:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Product not found.")


@router.get("/customers", response_model=List[CustomerOut])
def get_customers(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> List[CustomerOut]:
    """List B2B customer profiles for the user's company."""
    customers = catalog_service.list_customers(db, current_user.company_id)
    return [CustomerOut.model_validate(c) for c in customers]


@router.post("/customers", response_model=CustomerOut, status_code=status.HTTP_201_CREATED)
def create_customer(
    payload: CustomerCreate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> CustomerOut:
    """Create a new customer profile."""
    customer = catalog_service.create_customer(db, current_user.company_id, current_user.id, payload)
    return CustomerOut.model_validate(customer)


@router.post("/demo/load", response_model=DemoLoadResponse)
def load_demo_data(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> DemoLoadResponse:
    """Load 30 fictional electrical/MEP products, 5 demo customers, and 4 sample inquiries."""
    return catalog_service.load_demo_dataset(db, current_user.company_id, current_user.id)
