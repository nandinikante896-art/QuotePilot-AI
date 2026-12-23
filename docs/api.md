# QuotePilot AI — Phase 1 API Reference

Base URL (local development): `http://127.0.0.1:8000`  
Interactive OpenAPI / Swagger UI: `http://127.0.0.1:8000/docs`

## System Endpoints

| Method | Path | Auth | Description |
|--------|------|------|-------------|
| `GET` | `/` | None | Root metadata and docs link |
| `GET` | `/api/v1/health` | None | API status, DB connectivity, dialect, and safe AI mode label (no secrets) |
| `GET` | `/api/v1/system/roadmap` | None | Implementation status for Phases 1–8 |

## Authentication Endpoints

| Method | Path | Auth | Description |
|--------|------|------|-------------|
| `POST` | `/api/v1/auth/register` | None | Register a new user (and optional company workspace). Returns bearer token. |
| `POST` | `/api/v1/auth/login` | None | Authenticate with email and password. Returns bearer token and logs `USER_LOGIN`. |
| `GET` | `/api/v1/auth/me` | Bearer | Return authenticated user profile and company details. |

## Dashboard Endpoints

| Method | Path | Auth | Description |
|--------|------|------|-------------|
| `GET` | `/api/v1/dashboard/summary` | Bearer | Live KPI counts, estimated quotation value, status breakdown, monthly volume, 10 table counts, and recent audit activity. |
| `GET` | `/api/v1/dashboard/activity?limit=25` | Bearer | Recent append-only audit log entries for the user's company. |

## Catalog, Customers & Demo Data Endpoints (Phase 2)

| Method | Path | Auth | Description |
|--------|------|------|-------------|
| `GET` | `/api/v1/catalog/products` | Bearer | List/search/filter active products (`search`, `category`, `availability_status`). |
| `GET` | `/api/v1/catalog/categories` | Bearer | List distinct active product categories. |
| `POST` | `/api/v1/catalog/products` | Bearer | Add a new product to the catalog. |
| `PUT` | `/api/v1/catalog/products/{product_id}` | Bearer | Update an existing catalog product. |
| `DELETE` | `/api/v1/catalog/products/{product_id}` | Bearer | Delete a catalog product. |
| `GET` | `/api/v1/catalog/products/export` | Bearer | Export active catalog as CSV. |
| `POST` | `/api/v1/catalog/products/import` | Bearer | Import/upsert products from validated `.csv` upload. |
| `GET` | `/api/v1/customers` | Bearer | List B2B customer profiles. |
| `POST` | `/api/v1/customers` | Bearer | Create a customer profile. |
| `POST` | `/api/v1/demo/load` | Bearer | Idempotently load 30 fictional products, 5 demo customers, and 4 sample inquiries. |

## Inquiry Processing Endpoints (Phase 3)

| Method | Path | Auth | Description |
|--------|------|------|-------------|
| `GET` | `/api/v1/inquiries` | Bearer | List uploaded, manual, and demo inquiries for the company. |
| `GET` | `/api/v1/inquiries/{inquiry_id}` | Bearer | Retrieve a single inquiry and its extracted raw text. |
| `POST` | `/api/v1/inquiries/upload` | Bearer | Upload `.pdf`, `.docx`, `.xlsx`, or `.txt` inquiry and extract text safely. |
| `POST` | `/api/v1/inquiries/manual` | Bearer | Create an inquiry from manually pasted text and instructions. |
| `PUT` | `/api/v1/inquiries/{inquiry_id}` | Bearer | Edit/correct extracted inquiry text or delivery/installation notes. |

## AI Extraction & Product Matching Endpoints (Phase 4)

| Method | Path | Auth | Description |
|--------|------|------|-------------|
| `POST` | `/api/v1/inquiries/{inquiry_id}/extract` | Bearer | Extract structured items (LLM or demo rule-based mode) and match against product catalog. |
| `GET` | `/api/v1/inquiries/{inquiry_id}/items` | Bearer | Fetch extracted items and top alternative catalog matches. |
| `PUT` | `/api/v1/inquiries/{inquiry_id}/items/{item_id}` | Bearer | Confirm or override matched product, quantity, unit, or specifications (`human_corrected=True`). |

## Quotations & Deterministic Pricing Endpoints (Phase 5)

| Method | Path | Auth | Description |
|--------|------|------|-------------|
| `GET` | `/api/v1/quotations` | Bearer | List quotations for the company (`status`, `search` filters). |
| `GET` | `/api/v1/quotations/{quotation_id}` | Bearer | Retrieve full quotation with item-wise breakdown & approvals. |
| `POST` | `/api/v1/quotations/from-inquiry/{inquiry_id}` | Bearer | Create draft quotation from matched inquiry items using deterministic pricing. |
| `PUT` | `/api/v1/quotations/{quotation_id}/recalculate` | Bearer | Update line quantities/discounts, header discount, charges, or terms and recalculate. |
| `POST` | `/api/v1/pricing/preview` | Bearer | Stateless deterministic pricing calculation preview. |
| `POST` | `/api/v1/quotations/{quotation_id}/generate-pdf` | Bearer | Generate/regenerate professional ReportLab PDF for a quotation. |
| `GET` | `/api/v1/quotations/{quotation_id}/pdf` | Bearer | Download the quotation PDF (`application/pdf`). |
| `POST` | `/api/v1/quotations/{quotation_id}/submit-approval` | Bearer | Submit a draft/revised quotation to `pending_approval`. |
| `POST` | `/api/v1/quotations/{quotation_id}/review` | Bearer | Approve, reject, or request changes with reviewer & timestamp. |
| `POST` | `/api/v1/quotations/{quotation_id}/revise` | Bearer | Increment quotation version and mark `revised` for editing. |

## Analytics & Evaluation Endpoints (Phase 8)

| Method | Path | Auth | Description |
|--------|------|------|-------------|
| `GET` | `/api/v1/analytics/overview` | Bearer | Monthly volume, approval status counts, top product demand, and live AI/matching evaluation metrics. |
