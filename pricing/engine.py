"""
Deterministic Pricing Engine for QuotePilot AI.

All financial calculations use Python's `Decimal` with `ROUND_HALF_UP` to 2
decimal places (paise/cents) to avoid floating-point rounding drift.

GOLDEN RULE:
Prices, GST rates, and commercial terms come strictly from the company's
authoritative Product catalog and configured quotation settings — NEVER from an LLM.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from decimal import Decimal, InvalidOperation, ROUND_HALF_UP
from typing import List, Optional, Sequence

TWO_PLACES = Decimal("0.01")
THREE_PLACES = Decimal("0.001")
HUNDRED = Decimal("100")


class PricingValidationError(ValueError):
    """Raised when pricing inputs fail deterministic validation checks."""


def to_decimal(value: object, field_name: str) -> Decimal:
    """Safely convert a numeric input to Decimal."""
    try:
        return Decimal(str(value))
    except (InvalidOperation, ValueError, TypeError):
        raise PricingValidationError(f"Invalid numeric value for {field_name}: {value!r}")


def round_money(amount: Decimal) -> Decimal:
    """Round a monetary Decimal to 2 decimal places using standard commercial rounding."""
    return amount.quantize(TWO_PLACES, rounding=ROUND_HALF_UP)


@dataclass(frozen=True)
class LinePricingInput:
    line_number: int
    product_id: Optional[int]
    sku: Optional[str]
    product_name: str
    description: Optional[str]
    unit: str
    quantity: Decimal
    unit_price: Decimal
    gst_rate: Decimal
    discount_percent: Decimal = Decimal("0.00")


@dataclass(frozen=True)
class LinePricingResult:
    line_number: int
    product_id: Optional[int]
    sku: Optional[str]
    product_name: str
    description: Optional[str]
    unit: str
    quantity: Decimal
    unit_price: Decimal
    gross_amount: Decimal
    discount_percent: Decimal
    discount_amount: Decimal
    taxable_amount: Decimal
    gst_rate: Decimal
    gst_amount: Decimal
    line_total: Decimal


@dataclass(frozen=True)
class QuotationPricingResult:
    items: List[LinePricingResult] = field(default_factory=list)
    subtotal: Decimal = Decimal("0.00")
    discount_percent: Decimal = Decimal("0.00")
    discount_amount: Decimal = Decimal("0.00")
    taxable_amount: Decimal = Decimal("0.00")
    gst_amount: Decimal = Decimal("0.00")
    additional_charges: Decimal = Decimal("0.00")
    grand_total: Decimal = Decimal("0.00")


def calculate_quotation_pricing(
    lines: Sequence[LinePricingInput],
    *,
    quotation_discount_percent: Decimal = Decimal("0.00"),
    additional_charges: Decimal = Decimal("0.00"),
) -> QuotationPricingResult:
    """Deterministically compute line-item and quotation-level totals.

    Calculation order:
    1. For each line:
       - gross_amount = round(quantity * unit_price)
       - line_discount = round(gross_amount * (line_discount_percent / 100))
       - line_net_after_line_discount = gross_amount - line_discount
    2. Apply quotation-level discount % proportionally to each line's net amount
       so that GST is computed accurately on the post-discount taxable value.
    3. Compute line GST = round(line_taxable * (gst_rate / 100)).
    4. Sum totals and add additional_charges to produce grand_total.
    5. Validate arithmetic invariants before returning.
    """
    if not lines:
        raise PricingValidationError("At least one line item is required to calculate pricing.")

    q_disc_pct = to_decimal(quotation_discount_percent, "quotation_discount_percent").quantize(TWO_PLACES)
    add_charges = round_money(to_decimal(additional_charges, "additional_charges"))

    if q_disc_pct < Decimal("0") or q_disc_pct > HUNDRED:
        raise PricingValidationError("Quotation discount percent must be between 0 and 100.")
    if add_charges < Decimal("0"):
        raise PricingValidationError("Additional charges cannot be negative.")

    # Step 1: Compute per-line gross & line-level discount
    pre_quote_lines = []
    subtotal = Decimal("0.00")

    for line in lines:
        qty = to_decimal(line.quantity, f"line {line.line_number} quantity").quantize(THREE_PLACES)
        price = to_decimal(line.unit_price, f"line {line.line_number} unit_price").quantize(TWO_PLACES)
        gst_rate = to_decimal(line.gst_rate, f"line {line.line_number} gst_rate").quantize(TWO_PLACES)
        l_disc_pct = to_decimal(line.discount_percent, f"line {line.line_number} discount_percent").quantize(TWO_PLACES)

        if qty <= Decimal("0"):
            raise PricingValidationError(f"Line {line.line_number} quantity must be greater than 0.")
        if price < Decimal("0"):
            raise PricingValidationError(f"Line {line.line_number} unit_price cannot be negative.")
        if gst_rate < Decimal("0") or gst_rate > HUNDRED:
            raise PricingValidationError(f"Line {line.line_number} gst_rate must be between 0 and 100.")
        if l_disc_pct < Decimal("0") or l_disc_pct > HUNDRED:
            raise PricingValidationError(f"Line {line.line_number} discount_percent must be between 0 and 100.")

        gross = round_money(qty * price)
        line_disc_amt = round_money(gross * l_disc_pct / HUNDRED)
        net_after_line_disc = gross - line_disc_amt

        subtotal += net_after_line_disc
        pre_quote_lines.append((line, qty, price, gst_rate, l_disc_pct, gross, line_disc_amt, net_after_line_disc))

    # Step 2: Quotation-level discount & GST per line
    quote_discount_amount = round_money(subtotal * q_disc_pct / HUNDRED)
    taxable_total = Decimal("0.00")
    gst_total = Decimal("0.00")
    computed_items: List[LinePricingResult] = []

    for idx, (line, qty, price, gst_rate, l_disc_pct, gross, line_disc_amt, net_after_line) in enumerate(pre_quote_lines):
        if q_disc_pct > Decimal("0") and subtotal > Decimal("0"):
            if idx < len(pre_quote_lines) - 1:
                line_share_q_disc = round_money(net_after_line * q_disc_pct / HUNDRED)
            else:
                # Adjust final line by 1 paise if needed so sum of line taxables == subtotal - quote_discount_amount
                allocated_so_far = sum(
                    round_money(item_tuple[7] * q_disc_pct / HUNDRED)
                    for item_tuple in pre_quote_lines[:-1]
                )
                line_share_q_disc = quote_discount_amount - allocated_so_far
        else:
            line_share_q_disc = Decimal("0.00")

        line_taxable = net_after_line - line_share_q_disc
        line_gst = round_money(line_taxable * gst_rate / HUNDRED)
        line_total = line_taxable + line_gst

        taxable_total += line_taxable
        gst_total += line_gst

        computed_items.append(
            LinePricingResult(
                line_number=line.line_number,
                product_id=line.product_id,
                sku=line.sku,
                product_name=line.product_name,
                description=line.description,
                unit=line.unit,
                quantity=qty,
                unit_price=price,
                gross_amount=gross,
                discount_percent=l_disc_pct,
                discount_amount=line_disc_amt,
                taxable_amount=line_taxable,
                gst_rate=gst_rate,
                gst_amount=line_gst,
                line_total=line_total,
            )
        )

    grand_total = taxable_total + gst_total + add_charges

    # Step 5: Deterministic invariant validation
    if taxable_total != (subtotal - quote_discount_amount):
        raise PricingValidationError(
            f"Pricing invariant failed: taxable_total ({taxable_total}) != subtotal - discount ({subtotal - quote_discount_amount})."
        )
    if grand_total != (taxable_total + gst_total + add_charges):
        raise PricingValidationError("Pricing invariant failed: grand_total mismatch.")

    return QuotationPricingResult(
        items=computed_items,
        subtotal=subtotal,
        discount_percent=q_disc_pct,
        discount_amount=quote_discount_amount,
        taxable_amount=taxable_total,
        gst_amount=gst_total,
        additional_charges=add_charges,
        grand_total=grand_total,
    )
