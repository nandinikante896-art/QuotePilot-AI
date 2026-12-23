"""
Structured requirement extraction from customer inquiry text.

Supports two modes:
1. Demo Rule-Based Mode (default when LLM_API_KEY is not set):
   Deterministic regex/heuristic parser for numbered lists, bullet lists,
   and pipe-separated Excel rows. Clearly labeled as demo_rule_based.
2. LLM Mode (when LLM_API_KEY and LLM_PROVIDER are configured):
   Calls an OpenAI-compatible Chat Completions API requesting strict JSON output.

CRITICAL SAFETY RULE:
Neither mode ever extracts, invents, or outputs product prices, GST rates,
discounts, stock availability, or commercial terms.
"""

from __future__ import annotations

import json
import logging
import os
import re
from dataclasses import dataclass, field
from decimal import Decimal, InvalidOperation
from typing import List, Optional

import httpx

from backend.config import settings

logger = logging.getLogger(__name__)

_UNIT_WORDS = (
    "nos|no|pcs|pc|pieces|piece|units|unit|coils|coil|meters|meter|mtrs|mtr|m|"
    "boxes|box|bags|bag|sets|set|pairs|pair|rolls|roll|lengths|length|kg|kgs"
)

_UNIT_NORMALIZATION = {
    "no": "Nos",
    "nos": "Nos",
    "pc": "Nos",
    "pcs": "Nos",
    "piece": "Nos",
    "pieces": "Nos",
    "unit": "Nos",
    "units": "Nos",
    "coil": "Coil",
    "coils": "Coil",
    "m": "Meter",
    "mtr": "Meter",
    "mtrs": "Meter",
    "meter": "Meter",
    "meters": "Meter",
    "box": "Box",
    "boxes": "Box",
    "bag": "Bag",
    "bags": "Bag",
    "set": "Set",
    "sets": "Set",
    "pair": "Pair",
    "pairs": "Pair",
    "roll": "Roll",
    "rolls": "Roll",
    "length": "Length",
    "lengths": "Length",
    "kg": "Kg",
    "kgs": "Kg",
}


@dataclass
class ExtractedLine:
    product_name: str
    specifications: Optional[str] = None
    quantity: Decimal = Decimal("1.000")
    unit: str = "Nos"
    notes: Optional[str] = None


@dataclass
class ExtractionResult:
    mode: str  # "demo_rule_based" or "llm"
    items: List[ExtractedLine] = field(default_factory=list)
    delivery_requirements: Optional[str] = None
    installation_requirements: Optional[str] = None
    additional_instructions: Optional[str] = None


def _normalize_unit(raw_unit: Optional[str]) -> str:
    if not raw_unit:
        return "Nos"
    cleaned = raw_unit.strip().lower().rstrip(".")
    return _UNIT_NORMALIZATION.get(cleaned, raw_unit.strip().title())


def _parse_decimal(raw_qty: str) -> Decimal:
    try:
        val = Decimal(raw_qty.replace(",", "").strip())
        return val if val > 0 else Decimal("1.000")
    except (InvalidOperation, ValueError):
        return Decimal("1.000")


def _extract_metadata_lines(text: str) -> tuple[Optional[str], Optional[str], Optional[str]]:
    """Extract delivery, installation, and additional instruction clauses."""
    delivery_parts: List[str] = []
    install_parts: List[str] = []
    extra_parts: List[str] = []

    for line in text.splitlines():
        stripped = line.strip()
        lower = stripped.lower()
        if re.match(r"^delivery(\s+requirements?)?\s*:", lower):
            delivery_parts.append(stripped.split(":", 1)[1].strip())
        elif re.match(r"^installation(\s+requirements?)?\s*:", lower):
            install_parts.append(stripped.split(":", 1)[1].strip())
        elif re.match(r"^(additional\s+instructions?|notes?|remarks?)\s*:", lower):
            extra_parts.append(stripped.split(":", 1)[1].strip())

    return (
        " ".join(delivery_parts) or None,
        " ".join(install_parts) or None,
        " ".join(extra_parts) or None,
    )


def _is_non_item_line(stripped: str) -> bool:
    lower = stripped.lower()
    prefixes = (
        "fictional demo",
        "from:",
        "to:",
        "subject:",
        "project:",
        "please share",
        "required items",
        "need pricing",
        "requesting quotation",
        "delivery",
        "installation",
        "additional instructions",
        "notes:",
        "remarks:",
        "--- page",
        "--- sheet",
    )
    return any(lower.startswith(p) for p in prefixes)


def extract_with_demo_rules(raw_text: str) -> ExtractionResult:
    """Deterministic rule-based extractor usable without any LLM API key."""
    delivery, installation, additional = _extract_metadata_lines(raw_text)
    items: List[ExtractedLine] = []

    # Pattern A: "<item> [- or :] <qty> <unit>" (with optional leading bullet/number)
    pattern_qty_end = re.compile(
        rf"^(?:(?:\d+[\)\.]|[-*•])\s*)?(.+?)\s*[-:]\s*(\d+(?:[.,]\d+)?)\s*({_UNIT_WORDS})?\b(.*)$",
        re.IGNORECASE,
    )
    # Pattern B: "<qty> <unit> <item>" (e.g. "25 nos 16A MCB")
    pattern_qty_start = re.compile(
        rf"^(?:(?:\d+[\)\.]|[-*•])\s*)?(\d+(?:[.,]\d+)?)\s+({_UNIT_WORDS})\s+(?:of\s+)?(.+)$",
        re.IGNORECASE,
    )

    for raw_line in raw_text.splitlines():
        line = raw_line.strip()
        if not line or _is_non_item_line(line):
            continue

        # Handle pipe-delimited Excel/table rows: "Item | Qty | Unit"
        if "|" in line:
            cols = [c.strip() for c in line.split("|") if c.strip()]
            if len(cols) >= 2:
                # Skip header row
                if cols[0].lower() in {"item", "product", "description", "sku", "sr", "sl"}:
                    continue
                qty_val = None
                unit_val = "Nos"
                name_val = cols[0]
                for col in cols[1:]:
                    if re.fullmatch(r"\d+(?:[.,]\d+)?", col):
                        qty_val = _parse_decimal(col)
                    elif re.fullmatch(rf"({_UNIT_WORDS})", col, re.IGNORECASE):
                        unit_val = _normalize_unit(col)
                if qty_val is not None:
                    items.append(
                        ExtractedLine(
                            product_name=name_val,
                            quantity=qty_val,
                            unit=unit_val,
                        )
                    )
                    continue

        m_end = pattern_qty_end.match(line)
        if m_end:
            name_part = m_end.group(1).strip(" -:")
            qty_part = m_end.group(2)
            unit_part = m_end.group(3)
            trailing = m_end.group(4).strip(" -:,.")
            if name_part and len(name_part) >= 3:
                items.append(
                    ExtractedLine(
                        product_name=name_part,
                        specifications=trailing or None,
                        quantity=_parse_decimal(qty_part),
                        unit=_normalize_unit(unit_part),
                    )
                )
                continue

        m_start = pattern_qty_start.match(line)
        if m_start:
            qty_part = m_start.group(1)
            unit_part = m_start.group(2)
            name_part = m_start.group(3).strip()
            if name_part and len(name_part) >= 3:
                items.append(
                    ExtractedLine(
                        product_name=name_part,
                        quantity=_parse_decimal(qty_part),
                        unit=_normalize_unit(unit_part),
                    )
                )
                continue

        # Fallback: explicit numbered or bulleted line without clear quantity
        m_bullet = re.match(r"^(?:\d+[\)\.]|[-*•])\s+(.+)$", line)
        if m_bullet:
            text_item = m_bullet.group(1).strip()
            if len(text_item) >= 3:
                items.append(ExtractedLine(product_name=text_item))

    return ExtractionResult(
        mode="demo_rule_based",
        items=items,
        delivery_requirements=delivery,
        installation_requirements=installation,
        additional_instructions=additional,
    )


def extract_with_llm(raw_text: str) -> ExtractionResult:
    """Extract structured inquiry requirements via an OpenAI-compatible JSON endpoint."""
    base_url = os.getenv("LLM_BASE_URL", "https://api.openai.com/v1").rstrip("/")
    model = settings.llm_model or "gpt-4o-mini"

    system_prompt = (
        "You extract product requirements from B2B electrical/MEP customer inquiries. "
        "Return ONLY valid JSON with keys: "
        "delivery_requirements (string|null), installation_requirements (string|null), "
        "additional_instructions (string|null), items (array of objects with keys: "
        "product_name, specifications, quantity, unit, notes). "
        "NEVER invent or include prices, GST rates, discounts, stock status, or commercial terms."
    )

    payload = {
        "model": model,
        "temperature": 0.0,
        "response_format": {"type": "json_object"},
        "messages": [
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": raw_text[:15000]},
        ],
    }

    headers = {
        "Authorization": f"Bearer {settings.llm_api_key}",
        "Content-Type": "application/json",
    }

    with httpx.Client(timeout=30.0) as client:
        resp = client.post(f"{base_url}/chat/completions", headers=headers, json=payload)
        resp.raise_for_status()
        data = resp.json()

    content = data["choices"][0]["message"]["content"]
    parsed = json.loads(content)

    extracted_items: List[ExtractedLine] = []
    for raw_item in parsed.get("items", []):
        name = str(raw_item.get("product_name", "")).strip()
        if not name:
            continue
        extracted_items.append(
            ExtractedLine(
                product_name=name,
                specifications=raw_item.get("specifications") or None,
                quantity=_parse_decimal(str(raw_item.get("quantity", "1"))),
                unit=_normalize_unit(raw_item.get("unit")),
                notes=raw_item.get("notes") or None,
            )
        )

    return ExtractionResult(
        mode="llm",
        items=extracted_items,
        delivery_requirements=parsed.get("delivery_requirements") or None,
        installation_requirements=parsed.get("installation_requirements") or None,
        additional_instructions=parsed.get("additional_instructions") or None,
    )


def extract_requirements(raw_text: str) -> ExtractionResult:
    """Run LLM extraction when configured, otherwise use transparent demo rule-based mode."""
    if settings.is_llm_configured:
        try:
            return extract_with_llm(raw_text)
        except Exception as exc:
            logger.warning("LLM extraction failed (%s); falling back to demo rule-based mode.", exc)
    return extract_with_demo_rules(raw_text)
