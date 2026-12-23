"""Audit logging service for tracking key user and system events."""

from __future__ import annotations

from typing import Optional

from sqlalchemy.orm import Session

from models.orm import AuditLog


def record_audit_event(
    db: Session,
    *,
    action: str,
    entity_type: str,
    company_id: Optional[int] = None,
    user_id: Optional[int] = None,
    entity_id: Optional[str] = None,
    details: Optional[str] = None,
    ip_address: Optional[str] = None,
    commit: bool = True,
) -> AuditLog:
    """Persist an append-only audit log entry."""
    entry = AuditLog(
        company_id=company_id,
        user_id=user_id,
        action=action,
        entity_type=entity_type,
        entity_id=entity_id,
        details=details,
        ip_address=ip_address,
    )
    db.add(entry)
    if commit:
        db.commit()
        db.refresh(entry)
    else:
        db.flush()
    return entry
