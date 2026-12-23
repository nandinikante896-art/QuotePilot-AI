"""
REST API client used by the Streamlit frontend.

Keeps a clean boundary between UI and backend: the frontend never connects
directly to SQLite and never loads LLM API keys or secrets.
"""

from __future__ import annotations

import os
from typing import Any, Dict, Optional

import requests

API_BASE_URL = os.getenv("API_BASE_URL", "http://127.0.0.1:8000").rstrip("/")
REQUEST_TIMEOUT_SECONDS = 10


class APIError(Exception):
    """Raised when the FastAPI backend returns an error or cannot be reached."""

    def __init__(self, message: str, status_code: Optional[int] = None):
        super().__init__(message)
        self.message = message
        self.status_code = status_code


class QuotePilotClient:
    """Thin HTTP client wrapping QuotePilot AI FastAPI endpoints."""

    def __init__(self, base_url: str = API_BASE_URL):
        self.base_url = base_url.rstrip("/")

    def _request(
        self,
        method: str,
        path: str,
        *,
        token: Optional[str] = None,
        json_body: Optional[Dict[str, Any]] = None,
        params: Optional[Dict[str, Any]] = None,
    ) -> Any:
        url = f"{self.base_url}{path}"
        headers: Dict[str, str] = {"Accept": "application/json"}
        if token:
            headers["Authorization"] = f"Bearer {token}"

        try:
            response = requests.request(
                method=method,
                url=url,
                headers=headers,
                json=json_body,
                params=params,
                timeout=REQUEST_TIMEOUT_SECONDS,
            )
        except requests.exceptions.ConnectionError:
            raise APIError(
                f"Cannot reach QuotePilot API at {self.base_url}. "
                "Start the backend with: uvicorn backend.main:app --reload"
            )
        except requests.exceptions.Timeout:
            raise APIError("The backend API request timed out. Please try again.")
        except requests.RequestException as exc:
            raise APIError(f"Network error contacting backend API: {exc}")

        if response.status_code >= 400:
            detail = f"API error ({response.status_code})"
            try:
                body = response.json()
                if isinstance(body, dict) and body.get("detail"):
                    detail = str(body["detail"])
            except ValueError:
                pass
            raise APIError(detail, status_code=response.status_code)

        try:
            return response.json()
        except ValueError:
            raise APIError("Backend returned an invalid JSON response.", status_code=response.status_code)

    def get_health(self) -> Dict[str, Any]:
        return self._request("GET", "/api/v1/health")

    def get_roadmap(self) -> Dict[str, Any]:
        return self._request("GET", "/api/v1/system/roadmap")

    def login(self, email: str, password: str) -> Dict[str, Any]:
        return self._request(
            "POST",
            "/api/v1/auth/login",
            json_body={"email": email, "password": password},
        )

    def register(
        self,
        full_name: str,
        email: str,
        password: str,
        company_name: Optional[str] = None,
    ) -> Dict[str, Any]:
        return self._request(
            "POST",
            "/api/v1/auth/register",
            json_body={
                "full_name": full_name,
                "email": email,
                "password": password,
                "company_name": company_name or None,
            },
        )

    def get_me(self, token: str) -> Dict[str, Any]:
        return self._request("GET", "/api/v1/auth/me", token=token)

    def get_dashboard_summary(self, token: str) -> Dict[str, Any]:
        return self._request("GET", "/api/v1/dashboard/summary", token=token)

    # -----------------------------------------------------------------------
    # Phase 2: Product Catalog, Customers & Demo Data
    # -----------------------------------------------------------------------

    def list_products(
        self,
        token: str,
        *,
        search: Optional[str] = None,
        category: Optional[str] = None,
        availability_status: Optional[str] = None,
    ) -> Any:
        params: Dict[str, Any] = {}
        if search:
            params["search"] = search
        if category and category != "All":
            params["category"] = category
        if availability_status and availability_status != "All":
            params["availability_status"] = availability_status
        return self._request("GET", "/api/v1/catalog/products", token=token, params=params)

    def list_categories(self, token: str) -> Any:
        return self._request("GET", "/api/v1/catalog/categories", token=token)

    def create_product(self, token: str, payload: Dict[str, Any]) -> Dict[str, Any]:
        return self._request("POST", "/api/v1/catalog/products", token=token, json_body=payload)

    def update_product(self, token: str, product_id: int, payload: Dict[str, Any]) -> Dict[str, Any]:
        return self._request("PUT", f"/api/v1/catalog/products/{product_id}", token=token, json_body=payload)

    def delete_product(self, token: str, product_id: int) -> None:
        url = f"{self.base_url}/api/v1/catalog/products/{product_id}"
        try:
            resp = requests.delete(
                url,
                headers={"Authorization": f"Bearer {token}"},
                timeout=REQUEST_TIMEOUT_SECONDS,
            )
        except requests.RequestException as exc:
            raise APIError(f"Network error contacting backend API: {exc}")
        if resp.status_code >= 400:
            raise APIError(f"Failed to delete product ({resp.status_code})", status_code=resp.status_code)

    def export_products_csv(self, token: str) -> bytes:
        url = f"{self.base_url}/api/v1/catalog/products/export"
        try:
            resp = requests.get(
                url,
                headers={"Authorization": f"Bearer {token}"},
                timeout=REQUEST_TIMEOUT_SECONDS,
            )
        except requests.RequestException as exc:
            raise APIError(f"Network error exporting CSV: {exc}")
        if resp.status_code >= 400:
            raise APIError(f"CSV export failed ({resp.status_code})", status_code=resp.status_code)
        return resp.content

    def import_products_csv(
        self,
        token: str,
        filename: str,
        file_bytes: bytes,
        update_existing: bool = True,
    ) -> Dict[str, Any]:
        url = f"{self.base_url}/api/v1/catalog/products/import"
        try:
            resp = requests.post(
                url,
                headers={"Authorization": f"Bearer {token}"},
                params={"update_existing": str(update_existing).lower()},
                files={"file": (filename, file_bytes, "text/csv")},
                timeout=REQUEST_TIMEOUT_SECONDS,
            )
        except requests.RequestException as exc:
            raise APIError(f"Network error importing CSV: {exc}")
        if resp.status_code >= 400:
            detail = f"CSV import failed ({resp.status_code})"
            try:
                body = resp.json()
                if isinstance(body, dict) and body.get("detail"):
                    detail = str(body["detail"])
            except ValueError:
                pass
            raise APIError(detail, status_code=resp.status_code)
        return resp.json()

    def list_customers(self, token: str) -> Any:
        return self._request("GET", "/api/v1/customers", token=token)

    def create_customer(self, token: str, payload: Dict[str, Any]) -> Dict[str, Any]:
        return self._request("POST", "/api/v1/customers", token=token, json_body=payload)

    def load_demo_data(self, token: str) -> Dict[str, Any]:
        return self._request("POST", "/api/v1/demo/load", token=token)

    # -----------------------------------------------------------------------
    # Phase 3: Customer Inquiries & Document Upload
    # -----------------------------------------------------------------------

    def list_inquiries(self, token: str) -> Any:
        return self._request("GET", "/api/v1/inquiries", token=token)

    def upload_inquiry(
        self,
        token: str,
        filename: str,
        file_bytes: bytes,
        customer_id: Optional[int] = None,
    ) -> Dict[str, Any]:
        url = f"{self.base_url}/api/v1/inquiries/upload"
        data = {"customer_id": str(customer_id)} if customer_id is not None else {}
        try:
            resp = requests.post(
                url,
                headers={"Authorization": f"Bearer {token}"},
                data=data,
                files={"file": (filename, file_bytes)},
                timeout=REQUEST_TIMEOUT_SECONDS,
            )
        except requests.RequestException as exc:
            raise APIError(f"Network error uploading inquiry: {exc}")

        if resp.status_code >= 400:
            detail = f"Upload failed ({resp.status_code})"
            try:
                body = resp.json()
                if isinstance(body, dict) and body.get("detail"):
                    detail = str(body["detail"])
            except ValueError:
                pass
            raise APIError(detail, status_code=resp.status_code)
        return resp.json()

    def create_manual_inquiry(self, token: str, payload: Dict[str, Any]) -> Dict[str, Any]:
        return self._request("POST", "/api/v1/inquiries/manual", token=token, json_body=payload)

    def update_inquiry(self, token: str, inquiry_id: int, payload: Dict[str, Any]) -> Dict[str, Any]:
        return self._request("PUT", f"/api/v1/inquiries/{inquiry_id}", token=token, json_body=payload)

    # -----------------------------------------------------------------------
    # Phase 4: AI Requirement Extraction & Product Matching
    # -----------------------------------------------------------------------

    def extract_inquiry(self, token: str, inquiry_id: int) -> Dict[str, Any]:
        return self._request("POST", f"/api/v1/inquiries/{inquiry_id}/extract", token=token)

    def get_inquiry_items(self, token: str, inquiry_id: int) -> Dict[str, Any]:
        return self._request("GET", f"/api/v1/inquiries/{inquiry_id}/items", token=token)

    def update_extracted_item(
        self,
        token: str,
        inquiry_id: int,
        item_id: int,
        payload: Dict[str, Any],
    ) -> Dict[str, Any]:
        return self._request(
            "PUT",
            f"/api/v1/inquiries/{inquiry_id}/items/{item_id}",
            token=token,
            json_body=payload,
        )

    # -----------------------------------------------------------------------
    # Phase 5: Quotations & Deterministic Pricing Engine
    # -----------------------------------------------------------------------

    def list_quotations(
        self,
        token: str,
        *,
        status_filter: Optional[str] = None,
        search: Optional[str] = None,
        start_date: Optional[str] = None,
        end_date: Optional[str] = None,
    ) -> Any:
        params: Dict[str, Any] = {}
        if status_filter and status_filter != "All":
            params["status"] = status_filter
        if search:
            params["search"] = search
        if start_date:
            params["start_date"] = start_date
        if end_date:
            params["end_date"] = end_date
        return self._request("GET", "/api/v1/quotations", token=token, params=params)

    def get_quotation(self, token: str, quotation_id: int) -> Dict[str, Any]:
        return self._request("GET", f"/api/v1/quotations/{quotation_id}", token=token)

    def create_quotation_from_inquiry(
        self,
        token: str,
        inquiry_id: int,
        payload: Dict[str, Any],
    ) -> Dict[str, Any]:
        return self._request(
            "POST",
            f"/api/v1/quotations/from-inquiry/{inquiry_id}",
            token=token,
            json_body=payload,
        )

    def recalculate_quotation(
        self,
        token: str,
        quotation_id: int,
        payload: Dict[str, Any],
    ) -> Dict[str, Any]:
        return self._request(
            "PUT",
            f"/api/v1/quotations/{quotation_id}/recalculate",
            token=token,
            json_body=payload,
        )

    def generate_quotation_pdf(self, token: str, quotation_id: int) -> Dict[str, Any]:
        return self._request(
            "POST",
            f"/api/v1/quotations/{quotation_id}/generate-pdf",
            token=token,
        )

    def download_quotation_pdf(self, token: str, quotation_id: int) -> bytes:
        url = f"{self.base_url}/api/v1/quotations/{quotation_id}/pdf"
        try:
            resp = requests.get(
                url,
                headers={"Authorization": f"Bearer {token}"},
                timeout=REQUEST_TIMEOUT_SECONDS,
            )
        except requests.RequestException as exc:
            raise APIError(f"Network error downloading PDF: {exc}")
        if resp.status_code >= 400:
            raise APIError(f"PDF download failed ({resp.status_code})", status_code=resp.status_code)
        return resp.content


    # -----------------------------------------------------------------------
    # Phase 7: Human Approval Workflow & Revision Tracking
    # -----------------------------------------------------------------------

    def submit_for_approval(self, token: str, quotation_id: int) -> Dict[str, Any]:
        return self._request(
            "POST",
            f"/api/v1/quotations/{quotation_id}/submit-approval",
            token=token,
        )

    def review_quotation(
        self,
        token: str,
        quotation_id: int,
        decision: str,
        comments: Optional[str] = None,
    ) -> Dict[str, Any]:
        return self._request(
            "POST",
            f"/api/v1/quotations/{quotation_id}/review",
            token=token,
            json_body={"decision": decision, "comments": comments},
        )

    def revise_quotation(self, token: str, quotation_id: int) -> Dict[str, Any]:
        return self._request(
            "POST",
            f"/api/v1/quotations/{quotation_id}/revise",
            token=token,
        )
