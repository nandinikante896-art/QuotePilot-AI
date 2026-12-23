"""
Fuzzy product matching against the company's authoritative product catalog.

Confidence thresholds:
- >= 75.0: high_confidence (suggested match)
- 45.0 <= score < 75.0: needs_review (flagged for human confirmation)
- < 45.0: unmatched (no auto-selection; user must pick manually)
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import List, Optional, Sequence

from rapidfuzz import fuzz

from models import orm

HIGH_CONFIDENCE_THRESHOLD = 75.0
REVIEW_CONFIDENCE_THRESHOLD = 45.0


@dataclass
class CandidateMatch:
    product_id: int
    sku: str
    name: str
    category: str
    unit: str
    unit_price: float
    gst_rate: float
    availability_status: str
    confidence: float


@dataclass
class MatchOutcome:
    best_product_id: Optional[int]
    best_confidence: float
    match_status: str  # high_confidence, needs_review, unmatched
    alternatives: List[CandidateMatch] = field(default_factory=list)


def _score_product(query: str, product: orm.Product) -> float:
    """Compute a 0–100 fuzzy similarity score between an inquiry line and a catalog product."""
    q = query.strip().lower()
    if not q:
        return 0.0

    name_text = (product.name or "").lower()
    sku_text = (product.sku or "").lower()
    spec_text = (product.specifications or "").lower()
    combined_text = f"{sku_text} {name_text} {spec_text}".strip()

    # Exact SKU mention boosts confidence immediately
    if sku_text and sku_text in q:
        return 99.0

    score_name_set = fuzz.token_set_ratio(q, name_text)
    score_name_sort = fuzz.token_sort_ratio(q, name_text)
    score_combined = fuzz.token_set_ratio(q, combined_text)

    weighted = (0.50 * score_name_set) + (0.25 * score_name_sort) + (0.25 * score_combined)
    return round(min(100.0, max(0.0, weighted)), 2)


def match_item_to_catalog(
    product_name: str,
    specifications: Optional[str],
    catalog_products: Sequence[orm.Product],
    *,
    top_n: int = 4,
) -> MatchOutcome:
    """Match an extracted inquiry item against active catalog products.

    Low-confidence (<75%) and unmatched (<45%) items are NEVER auto-confirmed;
    they are explicitly flagged for human review.
    """
    if not catalog_products:
        return MatchOutcome(
            best_product_id=None,
            best_confidence=0.0,
            match_status="unmatched",
            alternatives=[],
        )

    query = f"{product_name} {specifications or ''}".strip()
    scored: List[CandidateMatch] = []

    for prod in catalog_products:
        conf = _score_product(query, prod)
        scored.append(
            CandidateMatch(
                product_id=prod.id,
                sku=prod.sku,
                name=prod.name,
                category=prod.category,
                unit=prod.unit,
                unit_price=float(prod.unit_price),
                gst_rate=float(prod.gst_rate),
                availability_status=prod.availability_status,
                confidence=conf,
            )
        )

    scored.sort(key=lambda c: c.confidence, reverse=True)
    top_candidates = scored[:top_n]
    best = top_candidates[0]

    if best.confidence >= HIGH_CONFIDENCE_THRESHOLD:
        return MatchOutcome(
            best_product_id=best.product_id,
            best_confidence=best.confidence,
            match_status="high_confidence",
            alternatives=top_candidates,
        )
    if best.confidence >= REVIEW_CONFIDENCE_THRESHOLD:
        return MatchOutcome(
            best_product_id=best.product_id,
            best_confidence=best.confidence,
            match_status="needs_review",
            alternatives=top_candidates,
        )

    # Below threshold: do not auto-select any product
    return MatchOutcome(
        best_product_id=None,
        best_confidence=best.confidence,
        match_status="unmatched",
        alternatives=top_candidates,
    )
