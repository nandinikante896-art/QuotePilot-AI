"""Customer Inquiry upload, manual entry, and inspection endpoints."""

from __future__ import annotations

from typing import List, Optional

from fastapi import APIRouter, Depends, File, Form, HTTPException, UploadFile, status
from sqlalchemy.orm import Session

from backend.deps import get_current_user
from database.session import get_db
from document_processing.extractor import DocumentExtractionError
from models.orm import User
from models.schemas import InquiryManualCreate, InquiryOut, InquiryUpdate
from services import inquiry_service

router = APIRouter(prefix="/api/v1/inquiries", tags=["Inquiries"])


@router.get("", response_model=List[InquiryOut])
def list_inquiries(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> List[InquiryOut]:
    """List all inquiries for the authenticated user's company."""
    return inquiry_service.list_inquiries(db, current_user.company_id)


@router.get("/{inquiry_id}", response_model=InquiryOut)
def get_inquiry(
    inquiry_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> InquiryOut:
    """Retrieve a single inquiry with extracted raw text."""
    inquiry = inquiry_service.get_inquiry(db, current_user.company_id, inquiry_id)
    if not inquiry:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Inquiry not found.")
    return inquiry


@router.post("/upload", response_model=InquiryOut, status_code=status.HTTP_201_CREATED)
async def upload_inquiry_document(
    file: UploadFile = File(...),
    customer_id: Optional[int] = Form(default=None),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> InquiryOut:
    """Upload a PDF, DOCX, XLSX, or TXT customer inquiry and extract text."""
    raw_bytes = await file.read()
    try:
        return inquiry_service.create_inquiry_from_upload(
            db,
            company_id=current_user.company_id,
            user_id=current_user.id,
            filename=file.filename or "",
            raw_bytes=raw_bytes,
            customer_id=customer_id,
        )
    except (DocumentExtractionError, ValueError) as exc:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc))


@router.post("/manual", response_model=InquiryOut, status_code=status.HTTP_201_CREATED)
def create_manual_inquiry(
    payload: InquiryManualCreate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> InquiryOut:
    """Create a customer inquiry from manually entered or pasted text."""
    try:
        return inquiry_service.create_manual_inquiry(
            db,
            company_id=current_user.company_id,
            user_id=current_user.id,
            payload=payload,
        )
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc))


@router.put("/{inquiry_id}", response_model=InquiryOut)
def update_inquiry(
    inquiry_id: int,
    payload: InquiryUpdate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> InquiryOut:
    """Edit extracted inquiry text or delivery/installation instructions."""
    try:
        updated = inquiry_service.update_inquiry(
            db,
            company_id=current_user.company_id,
            user_id=current_user.id,
            inquiry_id=inquiry_id,
            payload=payload,
        )
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc))

    if not updated:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Inquiry not found.")
    return updated
