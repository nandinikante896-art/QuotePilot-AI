"""FastAPI endpoints for AI/demo requirement extraction and catalog product matching."""

from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from backend.deps import get_current_user
from database.session import get_db
from models.orm import User
from models.schemas import ExtractedItemOut, ExtractedItemUpdate, ExtractionRunResponse
from services import extraction_service

router = APIRouter(prefix="/api/v1/inquiries", tags=["AI Extraction & Matching"])


@router.post("/{inquiry_id}/extract", response_model=ExtractionRunResponse)
def extract_and_match_inquiry(
    inquiry_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> ExtractionRunResponse:
    """Run requirement extraction and fuzzy catalog matching on an inquiry."""
    try:
        result = extraction_service.run_extraction_and_matching(
            db,
            company_id=current_user.company_id,
            user_id=current_user.id,
            inquiry_id=inquiry_id,
        )
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc))

    if not result:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Inquiry not found.")
    return result


@router.get("/{inquiry_id}/items", response_model=ExtractionRunResponse)
def get_extracted_items(
    inquiry_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> ExtractionRunResponse:
    """Fetch extracted items and candidate catalog matches for an inquiry."""
    result = extraction_service.get_extracted_items(
        db,
        company_id=current_user.company_id,
        inquiry_id=inquiry_id,
    )
    if not result:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Inquiry not found.")
    return result


@router.put("/{inquiry_id}/items/{item_id}", response_model=ExtractedItemOut)
def update_extracted_item(
    inquiry_id: int,
    item_id: int,
    payload: ExtractedItemUpdate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> ExtractedItemOut:
    """Confirm or override a matched catalog product, quantity, unit, or specs."""
    try:
        updated = extraction_service.update_extracted_item(
            db,
            company_id=current_user.company_id,
            user_id=current_user.id,
            inquiry_id=inquiry_id,
            item_id=item_id,
            payload=payload,
        )
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc))

    if not updated:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Extracted item not found.")
    return updated
