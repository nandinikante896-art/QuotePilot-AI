"""Authentication endpoints (login, register, current user profile)."""

from __future__ import annotations

import re

from fastapi import APIRouter, Depends, HTTPException, Request, status
from sqlalchemy.orm import Session

from backend.config import settings
from backend.deps import get_current_user
from backend.security import create_access_token, hash_password, verify_password
from database.session import get_db
from models.orm import Company, User
from models.schemas import (
    CompanyOut,
    LoginRequest,
    RegisterRequest,
    TokenResponse,
    UserOut,
    UserProfileResponse,
)
from services.audit_service import record_audit_event

router = APIRouter(prefix="/api/v1/auth", tags=["Authentication"])

_EMAIL_REGEX = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")


@router.post("/register", response_model=TokenResponse, status_code=status.HTTP_201_CREATED)
def register(payload: RegisterRequest, request: Request, db: Session = Depends(get_db)) -> TokenResponse:
    """Create a new user account and workspace company (if company_name provided)."""
    email = payload.email.strip().lower()
    if not _EMAIL_REGEX.match(email):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Please provide a valid email address.",
        )

    existing = db.query(User).filter(User.email == email).first()
    if existing:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="An account with this email already exists.",
        )

    company_name = (payload.company_name or "").strip()
    if company_name:
        company = Company(
            name=company_name,
            country="India",
            default_currency="INR",
            default_validity_days=30,
            is_demo=False,
        )
        db.add(company)
        db.flush()
    else:
        company = db.query(Company).first()
        if not company:
            company = Company(
                name=f"{payload.full_name.strip()} Workspace",
                country="India",
                default_currency="INR",
                default_validity_days=30,
                is_demo=False,
            )
            db.add(company)
            db.flush()

    user = User(
        company_id=company.id,
        email=email,
        full_name=payload.full_name.strip(),
        hashed_password=hash_password(payload.password),
        role="admin",
        is_active=True,
        is_demo=False,
    )
    db.add(user)
    db.flush()

    record_audit_event(
        db,
        action="USER_REGISTERED",
        entity_type="user",
        entity_id=str(user.id),
        company_id=company.id,
        user_id=user.id,
        details=f"New account registered for {user.email}.",
        ip_address=request.client.host if request.client else None,
        commit=False,
    )
    db.commit()
    db.refresh(user)
    db.refresh(company)

    token = create_access_token(
        user_id=user.id,
        email=user.email,
        role=user.role,
        company_id=company.id,
    )
    return TokenResponse(
        access_token=token,
        expires_in_minutes=settings.access_token_expire_minutes,
        user=UserOut.model_validate(user),
        company=CompanyOut.model_validate(company),
    )


@router.post("/login", response_model=TokenResponse)
def login(payload: LoginRequest, request: Request, db: Session = Depends(get_db)) -> TokenResponse:
    """Authenticate a user with email and password and issue a signed bearer token."""
    email = payload.email.strip().lower()
    user = db.query(User).filter(User.email == email).first()

    if not user or not verify_password(payload.password, user.hashed_password):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid email or password.",
        )

    if not user.is_active:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="This user account has been deactivated.",
        )

    company = db.query(Company).filter(Company.id == user.company_id).first()
    if not company:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Associated company workspace not found.",
        )

    record_audit_event(
        db,
        action="USER_LOGIN",
        entity_type="user",
        entity_id=str(user.id),
        company_id=company.id,
        user_id=user.id,
        details=f"Successful login by {user.email}.",
        ip_address=request.client.host if request.client else None,
    )

    token = create_access_token(
        user_id=user.id,
        email=user.email,
        role=user.role,
        company_id=company.id,
    )
    return TokenResponse(
        access_token=token,
        expires_in_minutes=settings.access_token_expire_minutes,
        user=UserOut.model_validate(user),
        company=CompanyOut.model_validate(company),
    )


@router.get("/me", response_model=UserProfileResponse)
def get_me(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> UserProfileResponse:
    """Return the authenticated user's profile and company workspace details."""
    company = db.query(Company).filter(Company.id == current_user.company_id).first()
    if not company:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Company profile not found.",
        )
    return UserProfileResponse(
        user=UserOut.model_validate(current_user),
        company=CompanyOut.model_validate(company),
    )
