"""
Database initialization and optional local demo seeding.

Creates all database tables if they do not exist. When ENABLE_DEMO_MODE is true,
creates ONE fictional demo supplier company and ONE demo user account so the user
can log in immediately after setup. No fake quotations or fake metrics are seeded
in Phase 1; synthetic catalog/sample data belongs to Phase 2.
"""

from __future__ import annotations

import logging

from sqlalchemy.engine import Engine
from sqlalchemy.orm import Session

from backend.config import settings
from backend.security import hash_password
from database.base import Base
from database.session import SessionLocal, engine as default_engine

# Import ORM models so SQLAlchemy registers every table on Base.metadata
from models import orm  # noqa: F401

logger = logging.getLogger(__name__)


def create_tables(db_engine: Engine | None = None) -> None:
    """Create all database tables defined in models.orm."""
    target_engine = db_engine or default_engine
    Base.metadata.create_all(bind=target_engine)


def seed_initial_demo_account(db: Session) -> None:
    """Seed one clearly fictional demo company and demo login account if enabled."""
    if not settings.enable_demo_mode:
        return

    existing_user = (
        db.query(orm.User)
        .filter(orm.User.email == settings.demo_user_email)
        .first()
    )
    if existing_user:
        return

    company = db.query(orm.Company).filter(orm.Company.is_demo.is_(True)).first()
    if not company:
        company = orm.Company(
            name="VoltEdge Electrical & MEP Supply (Demo)",
            address="Plot 42, Industrial Estate, Phase II (Fictional Demo Address)",
            city="Pune",
            state="Maharashtra",
            country="India",
            gstin="27AABCV0000D1Z5",
            email="sales@voltedge-demo.local",
            phone="+91-00000-00000",
            website="https://example.local",
            default_currency="INR",
            default_payment_terms="50% advance with PO, 50% prior to dispatch (Demo default)",
            default_validity_days=30,
            is_demo=True,
        )
        db.add(company)
        db.flush()

    demo_user = orm.User(
        company_id=company.id,
        email=settings.demo_user_email,
        full_name=settings.demo_user_name,
        hashed_password=hash_password(settings.demo_user_password),
        role="admin",
        is_active=True,
        is_demo=True,
    )
    db.add(demo_user)
    db.flush()

    db.add(
        orm.AuditLog(
            company_id=company.id,
            user_id=demo_user.id,
            action="DEMO_WORKSPACE_INITIALIZED",
            entity_type="company",
            entity_id=str(company.id),
            details="Initialized fictional demo company and local demo login account (Phase 1).",
        )
    )
    db.commit()
    logger.info("Initialized demo workspace and account: %s", settings.demo_user_email)


def init_db() -> None:
    """Create schema tables and optionally seed the initial demo login account."""
    create_tables(default_engine)
    db = SessionLocal()
    try:
        seed_initial_demo_account(db)
    finally:
        db.close()
