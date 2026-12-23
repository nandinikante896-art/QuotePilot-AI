# QuotePilot AI

**AI-Powered Quotation & RFP Automation Platform** for electrical suppliers, MEP contractors, and B2B distributors.

> **Current Status: Phase 1 Complete (Foundation, Database, Auth & Enterprise Dashboard)**  
> Built incrementally in 8 testable phases. Upcoming modules (catalog CRUD, document parsing, AI extraction, deterministic pricing, PDF export, approvals, analytics) will be implemented phase by phase.

---

## Architecture Overview

QuotePilot AI keeps a strict separation of concerns:

- **Frontend (`frontend/`)**: Streamlit enterprise SaaS UI with custom navy/white/blue CSS, interactive Plotly charts, authentication gate, and live REST API client (`frontend/api_client.py`). Never accesses the database or LLM secrets directly.
- **Backend (`backend/`)**: FastAPI REST API with Pydantic v2 validation, PBKDF2 password hashing, HMAC-SHA256 signed bearer tokens, CORS controls, and audit logging.
- **Database (`database/` & `models/`)**: SQLAlchemy ORM with 10 normalized tables (`companies`, `users`, `customers`, `products`, `inquiries`, `extracted_inquiry_items`, `quotations`, `quotation_items`, `approval_records`, `audit_logs`). Uses SQLite for local development and exact `Numeric` columns for money/tax fields, ready to migrate to PostgreSQL by changing `DATABASE_URL`.
- **Future Modular Packages**: `ai_engine/` (Phase 4), `document_processing/` (Phase 3), and `pricing/` (Phase 5).

### Core Safety Principle
An LLM will **never** invent product prices, GST rates, discounts, stock availability, or commercial terms. All commercial calculations will be performed by deterministic Python code (`Decimal`) and finalized by human approval.

---

## Project Structure

```text
QuotePilot AI/
├── frontend/                 # Streamlit UI, custom CSS, REST API client
├── backend/                  # FastAPI app, config, security, dependencies, routers
├── database/                 # SQLAlchemy Base, engine/session, init & demo seeder
├── models/                   # ORM models (10 tables) & Pydantic schemas
├── services/                 # Audit logging & dashboard aggregation services
├── ai_engine/                # Placeholder for Phase 4 extraction & matching
├── document_processing/      # Placeholder for Phase 3 PDF/DOCX/XLSX/TXT parsing
├── pricing/                  # Placeholder for Phase 5 deterministic pricing engine
├── tests/                    # Automated pytest tests
├── sample_data/              # Placeholder for Phase 2 fictional demo data
├── generated_quotes/         # Output directory for Phase 6 quotation PDFs
├── uploads/                  # Private storage for Phase 3 uploaded documents
├── docs/                     # Architecture and API documentation
├── .env.example              # Safe environment variable template
├── .gitignore
└── requirements.txt
```

---

## Local Setup (Windows PowerShell)

### 1. Create and activate a virtual environment
```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
```

### 2. Install Phase 1 dependencies
```powershell
pip install -r requirements.txt
```

### 3. Configure environment variables
```powershell
Copy-Item .env.example .env
```
Edit `.env` to set a strong `SECRET_KEY` and review local demo settings. Leave `LLM_API_KEY` empty to run in transparent **Demo Rule-Based Mode**.

### 4. Run automated tests
```powershell
pytest -v
```

### 5. Start the FastAPI backend (Terminal 1)
```powershell
uvicorn backend.main:app --reload --host 127.0.0.1 --port 8000
```
Interactive API docs will be available at `http://127.0.0.1:8000/docs`.

### 6. Start the Streamlit frontend (Terminal 2)
```powershell
streamlit run frontend/app.py
```
Open `http://localhost:8501` in your browser.

### Demo Login (Local Development Only)
When `ENABLE_DEMO_MODE=true`, Phase 1 seeds **one fictional demo company** (`VoltEdge Electrical & MEP Supply (Demo)`) and **one local demo user** configured via `.env`:
- Email: `demo@quotepilot.local`
- Password: `DemoPass@2026` *(override `DEMO_USER_PASSWORD` in `.env`)*

You can also register a brand-new workspace account directly on the Sign In screen.

---

## Implementation Phases

1. **Phase 1 (Current):** Project structure, 10-table SQLAlchemy database, FastAPI REST API, authentication, audit logs, and Streamlit dashboard.
2. **Phase 2 (Next):** Product catalog CRUD, CSV import/export, 30 fictional electrical/MEP products, sample customers, and sample inquiries.
3. **Phase 3:** Customer inquiry upload (PDF, DOCX, XLSX, TXT) and manual entry.
4. **Phase 4:** AI requirement extraction (LLM or demo rule-based mode) and fuzzy product matching with confidence scores.
5. **Phase 5:** Deterministic pricing engine (discounts, GST, additional charges).
6. **Phase 6:** Professional quotation PDF generation with ReportLab.
7. **Phase 7:** Human approval workflow and searchable quotation history.
8. **Phase 8:** Analytics, evaluation metrics, full tests, and deployment preparation.

---

## Security Notice (MVP)

This MVP stores secrets exclusively in environment variables, validates inputs with Pydantic, hashes passwords with salted PBKDF2-HMAC-SHA256, and signs bearer tokens with HMAC-SHA256. **Do not claim audited production security** without adding HTTPS, rate limiting, proper session revocation/MFA, formal security testing, and managed secrets storage.
