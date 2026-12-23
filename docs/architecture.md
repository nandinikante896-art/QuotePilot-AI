# QuotePilot AI — Architecture Documentation

## High-Level System Architecture

```mermaid
flowchart LR
    UI["Streamlit Frontend (frontend/)"] -->|REST JSON + Bearer Token| API["FastAPI Backend (backend/)"]
    API --> SVC["Services Layer (services/)"]
    SVC --> DB["SQLAlchemy ORM (database/, models/)"]
    DB --> SQLITE[("SQLite (Dev) / PostgreSQL (Prod)")]
    API -.->|Phase 3| DOC["document_processing/"]
    API -.->|Phase 4| AI["ai_engine/ (LLM or Demo Rules)"]
    API -.->|Phase 5| PRICE["pricing/ (Deterministic Decimal)"]
    API -.->|Phase 6| PDF["ReportLab PDF -> generated_quotes/"]
```

## Database Entity-Relationship Overview

```mermaid
erDiagram
    companies ||--o{ users : has
    companies ||--o{ customers : serves
    companies ||--o{ products : stocks
    companies ||--o{ inquiries : receives
    companies ||--o{ quotations : issues
    companies ||--o{ audit_logs : records
    customers ||--o{ inquiries : submits
    customers ||--o{ quotations : receives
    inquiries ||--o{ extracted_inquiry_items : contains
    products ||--o{ extracted_inquiry_items : matches
    inquiries ||--o{ quotations : generates
    quotations ||--o{ quotation_items : contains
    products ||--o{ quotation_items : references
    quotations ||--o{ approval_records : reviewed_by
    users ||--o{ approval_records : submits
    users ||--o{ audit_logs : performs
```

## Key Architectural Decisions

1. **API-first boundary:** Streamlit never imports SQLAlchemy models or reads `LLM_API_KEY`. This allows replacing Streamlit with React/Next.js later without rewriting backend logic.
2. **PostgreSQL migration readiness:**
   - Standard SQLAlchemy column types (`Integer`, `String`, `Text`, `Numeric`, `DateTime(timezone=True)`, `Boolean`).
   - SQLite-specific `PRAGMA foreign_keys=ON` and `check_same_thread=False` are applied strictly when `DATABASE_URL` begins with `sqlite`.
   - Switching to PostgreSQL requires updating `DATABASE_URL` and installing `psycopg2-binary`.
3. **Financial accuracy:** All prices, quantities, discounts, GST rates, and totals use `Numeric` (`Decimal` in Python) to prevent floating-point rounding errors.
4. **Honest metrics:** Empty tables report `0` counts and `null` (`—` in UI) for average processing time rather than fabricated placeholder numbers.
