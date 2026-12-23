"""
Validated document text extraction for customer inquiries.

Supports PDF (PyMuPDF), DOCX (python-docx), XLSX (pandas + openpyxl), and TXT.
Security rules:
- Only allowlisted extensions (.pdf, .docx, .xlsx, .txt) are accepted.
- File size is checked against MAX_UPLOAD_SIZE_MB before processing.
- Uploaded files are saved with UUID-prefixed sanitized names and are NEVER executed.
"""

from __future__ import annotations

import io
import re
import uuid
from pathlib import Path
from typing import Tuple

import docx
import fitz  # PyMuPDF
import pandas as pd

ALLOWED_EXTENSIONS = {".pdf", ".docx", ".xlsx", ".txt"}


class DocumentExtractionError(Exception):
    """Raised when an uploaded file is invalid, unsupported, or unreadable."""


def validate_upload(filename: str, raw_bytes: bytes, max_size_mb: int) -> str:
    """Validate file extension and size. Returns normalized lowercase extension without dot."""
    if not filename:
        raise DocumentExtractionError("Uploaded file must have a valid filename.")

    ext = Path(filename).suffix.lower()
    if ext not in ALLOWED_EXTENSIONS:
        allowed = ", ".join(sorted(ALLOWED_EXTENSIONS))
        raise DocumentExtractionError(
            f"Unsupported file type '{ext or 'none'}'. Allowed formats: {allowed}."
        )

    if len(raw_bytes) == 0:
        raise DocumentExtractionError("Uploaded file is empty.")

    max_bytes = max_size_mb * 1024 * 1024
    if len(raw_bytes) > max_bytes:
        raise DocumentExtractionError(
            f"File exceeds maximum allowed size of {max_size_mb} MB."
        )

    return ext.lstrip(".")


def save_uploaded_file_safely(
    upload_dir: str,
    company_id: int,
    original_filename: str,
    raw_bytes: bytes,
) -> str:
    """Store uploaded bytes in a private company subfolder with a sanitized UUID filename."""
    safe_base = re.sub(r"[^A-Za-z0-9._-]", "_", Path(original_filename).name)
    unique_name = f"{uuid.uuid4().hex[:12]}_{safe_base}"
    target_dir = Path(upload_dir) / f"company_{company_id}"
    target_dir.mkdir(parents=True, exist_ok=True)
    target_path = target_dir / unique_name
    target_path.write_bytes(raw_bytes)
    return str(target_path)


def extract_text_from_pdf(raw_bytes: bytes) -> str:
    """Extract text page-by-page from a PDF using PyMuPDF."""
    try:
        doc = fitz.open(stream=raw_bytes, filetype="pdf")
    except Exception as exc:
        raise DocumentExtractionError(f"Could not open PDF file: {exc}")

    pages: list[str] = []
    try:
        for page_index, page in enumerate(doc, start=1):
            text = (page.get_text("text") or "").strip()
            if text:
                pages.append(f"--- Page {page_index} ---\n{text}")
    finally:
        doc.close()

    combined = "\n\n".join(pages).strip()
    if not combined:
        raise DocumentExtractionError(
            "No extractable text found in PDF (it may be a scanned image PDF)."
        )
    return combined


def extract_text_from_docx(raw_bytes: bytes) -> str:
    """Extract paragraphs and table rows from a DOCX document."""
    try:
        document = docx.Document(io.BytesIO(raw_bytes))
    except Exception as exc:
        raise DocumentExtractionError(f"Could not open DOCX file: {exc}")

    parts: list[str] = []
    for para in document.paragraphs:
        text = para.text.strip()
        if text:
            parts.append(text)

    for table in document.tables:
        for row in table.rows:
            cells = [cell.text.strip().replace("\n", " ") for cell in row.cells]
            if any(cells):
                parts.append(" | ".join(cells))

    combined = "\n".join(parts).strip()
    if not combined:
        raise DocumentExtractionError("No readable text found in DOCX file.")
    return combined


def extract_text_from_xlsx(raw_bytes: bytes) -> str:
    """Extract tabular data from all sheets of an Excel (.xlsx) workbook."""
    try:
        excel = pd.ExcelFile(io.BytesIO(raw_bytes), engine="openpyxl")
    except Exception as exc:
        raise DocumentExtractionError(f"Could not open XLSX file: {exc}")

    sheet_blocks: list[str] = []
    for sheet_name in excel.sheet_names:
        df = excel.parse(sheet_name=sheet_name, dtype=str).fillna("")
        # Drop completely empty rows and columns
        df = df.loc[
            df.apply(lambda r: any(str(v).strip() != "" for v in r), axis=1),
            df.apply(lambda c: any(str(v).strip() != "" for v in c), axis=0),
        ]
        if df.empty:
            continue
        lines = [f"--- Sheet: {sheet_name} ---"]
        headers = [str(col).strip() for col in df.columns]
        lines.append(" | ".join(headers))
        for _, row in df.iterrows():
            lines.append(" | ".join(str(val).strip() for val in row.tolist()))
        sheet_blocks.append("\n".join(lines))

    combined = "\n\n".join(sheet_blocks).strip()
    if not combined:
        raise DocumentExtractionError("No non-empty rows found in XLSX workbook.")
    return combined


def extract_text_from_txt(raw_bytes: bytes) -> str:
    """Decode plain text bytes using UTF-8 with Latin-1 fallback."""
    for encoding in ("utf-8-sig", "utf-8", "latin-1"):
        try:
            text = raw_bytes.decode(encoding).strip()
            if not text:
                raise DocumentExtractionError("TXT file contains no text.")
            return text
        except UnicodeDecodeError:
            continue
    raise DocumentExtractionError("Could not decode TXT file.")


def extract_inquiry_text(
    filename: str,
    raw_bytes: bytes,
    max_size_mb: int = 10,
) -> Tuple[str, str]:
    """Validate and extract normalized text from PDF, DOCX, XLSX, or TXT.

    Returns (source_type, extracted_text).
    """
    source_type = validate_upload(filename, raw_bytes, max_size_mb=max_size_mb)
    if source_type == "pdf":
        return source_type, extract_text_from_pdf(raw_bytes)
    if source_type == "docx":
        return source_type, extract_text_from_docx(raw_bytes)
    if source_type == "xlsx":
        return source_type, extract_text_from_xlsx(raw_bytes)
    if source_type == "txt":
        return source_type, extract_text_from_txt(raw_bytes)
    raise DocumentExtractionError(f"Unsupported source type: {source_type}")
