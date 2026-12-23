"""
Professional Quotation PDF Generator using ReportLab.

Produces clean A4 B2B commercial quotation PDFs with:
- Company header & optional logo
- Quotation metadata (number, date, validity, status, version)
- Customer billing/shipping/GSTIN details
- Itemized product table (SKU, description, qty, rate, GST, line total)
- Totals summary box (Subtotal, Discount, Taxable, GST, Additional Charges, Grand Total)
- Configurable Terms & Conditions + Signatory block
"""

from __future__ import annotations

from datetime import date
from decimal import Decimal
from pathlib import Path
from typing import Optional

from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import mm
from reportlab.platypus import (
    Image,
    Paragraph,
    SimpleDocTemplate,
    Spacer,
    Table,
    TableStyle,
)

from models import orm

NAVY = colors.HexColor("#0F1F3D")
ACCENT_BLUE = colors.HexColor("#2563EB")
SLATE_TEXT = colors.HexColor("#475569")
LIGHT_BG = colors.HexColor("#F4F7FB")
BORDER_GRAY = colors.HexColor("#CBD5E1")


def _fmt_money(value: object, currency: str) -> str:
    prefix = "Rs. " if currency.upper() == "INR" else f"{currency.upper()} "
    amt = Decimal(str(value or 0))
    return f"{prefix}{amt:,.2f}"


def _esc(text: Optional[str]) -> str:
    if not text:
        return ""
    return (
        str(text)
        .replace("&", "&amp;")
        .replace("<", "&lt;")
        .replace(">", "&gt;")
        .replace("\n", "<br/>")
    )


def generate_quotation_pdf(
    quotation: orm.Quotation,
    company: orm.Company,
    customer: Optional[orm.Customer],
    output_dir: str,
) -> str:
    """Render a professional A4 quotation PDF and return its file path."""
    target_dir = Path(output_dir) / f"company_{company.id}"
    target_dir.mkdir(parents=True, exist_ok=True)
    filename = f"{quotation.quotation_number}_v{quotation.version}.pdf"
    pdf_path = target_dir / filename

    doc = SimpleDocTemplate(
        str(pdf_path),
        pagesize=A4,
        leftMargin=14 * mm,
        rightMargin=14 * mm,
        topMargin=14 * mm,
        bottomMargin=14 * mm,
        title=f"Quotation {quotation.quotation_number}",
        author=company.name,
    )

    styles = getSampleStyleSheet()
    style_title = ParagraphStyle(
        "QPTitle",
        parent=styles["Normal"],
        fontName="Helvetica-Bold",
        fontSize=16,
        textColor=NAVY,
        leading=20,
    )
    style_sub = ParagraphStyle(
        "QPSub",
        parent=styles["Normal"],
        fontName="Helvetica",
        fontSize=8.5,
        textColor=SLATE_TEXT,
        leading=12,
    )
    style_section = ParagraphStyle(
        "QPSection",
        parent=styles["Normal"],
        fontName="Helvetica-Bold",
        fontSize=9.5,
        textColor=NAVY,
        leading=13,
    )
    style_cell = ParagraphStyle(
        "QPCell",
        parent=styles["Normal"],
        fontName="Helvetica",
        fontSize=8,
        textColor=colors.HexColor("#0F172A"),
        leading=10.5,
    )
    style_cell_bold = ParagraphStyle(
        "QPCellBold",
        parent=style_cell,
        fontName="Helvetica-Bold",
    )

    story = []

    # ------------------------------------------------------------------
    # 1. Header: Company Info + Logo + Quotation Badge
    # ------------------------------------------------------------------
    company_lines = [f"<b>{_esc(company.name)}</b>"]
    if company.address:
        company_lines.append(_esc(company.address))
    city_state = ", ".join(p for p in [company.city, company.state, company.country] if p)
    if city_state:
        company_lines.append(_esc(city_state))
    contact_bits = []
    if company.gstin:
        contact_bits.append(f"GSTIN: {_esc(company.gstin)}")
    if company.phone:
        contact_bits.append(f"Ph: {_esc(company.phone)}")
    if company.email:
        contact_bits.append(f"Email: {_esc(company.email)}")
    if contact_bits:
        company_lines.append(" | ".join(contact_bits))

    left_header_content = []
    if company.logo_path and Path(company.logo_path).is_file():
        try:
            left_header_content.append(Image(company.logo_path, width=28 * mm, height=14 * mm))
            left_header_content.append(Spacer(1, 3))
        except Exception:
            pass
    left_header_content.append(Paragraph("<br/>".join(company_lines), style_sub))

    issue_date = quotation.created_at.date() if quotation.created_at else date.today()
    valid_str = quotation.valid_until.strftime("%d %b %Y") if quotation.valid_until else "As per terms"
    status_label = quotation.status.replace("_", " ").upper()

    meta_html = (
        f"<b>QUOTATION</b><br/>"
        f"No: <b>{_esc(quotation.quotation_number)}</b> (v{quotation.version})<br/>"
        f"Date: {issue_date.strftime('%d %b %Y')}<br/>"
        f"Valid Until: {valid_str}<br/>"
        f"Status: <b>{_esc(status_label)}</b>"
    )

    header_table = Table(
        [[left_header_content, Paragraph(meta_html, ParagraphStyle("MetaRight", parent=style_sub, alignment=2))]],
        colWidths=[118 * mm, 64 * mm],
    )
    header_table.setStyle(
        TableStyle(
            [
                ("VALIGN", (0, 0), (-1, -1), "TOP"),
                ("LINEBELOW", (0, 0), (-1, 0), 1.5, NAVY),
                ("BOTTOMPADDING", (0, 0), (-1, 0), 8),
            ]
        )
    )
    story.append(header_table)
    story.append(Spacer(1, 8))

    # ------------------------------------------------------------------
    # 2. Customer Details Block
    # ------------------------------------------------------------------
    if customer:
        cust_lines = [f"<b>To: {_esc(customer.name)}</b>"]
        if customer.contact_person:
            cust_lines.append(f"Attn: {_esc(customer.contact_person)}")
        if customer.billing_address:
            cust_lines.append(f"Billing Address: {_esc(customer.billing_address)}")
        if customer.shipping_address and customer.shipping_address != customer.billing_address:
            cust_lines.append(f"Site / Shipping: {_esc(customer.shipping_address)}")
        c_bits = []
        if customer.gstin:
            c_bits.append(f"GSTIN: {_esc(customer.gstin)}")
        if customer.phone:
            c_bits.append(f"Ph: {_esc(customer.phone)}")
        if customer.email:
            c_bits.append(f"Email: {_esc(customer.email)}")
        if c_bits:
            cust_lines.append(" | ".join(c_bits))
    else:
        cust_lines = ["<b>To: Valued Customer</b>", "Customer profile not assigned."]

    cust_table = Table([[Paragraph("<br/>".join(cust_lines), style_sub)]], colWidths=[182 * mm])
    cust_table.setStyle(
        TableStyle(
            [
                ("BACKGROUND", (0, 0), (-1, -1), LIGHT_BG),
                ("BOX", (0, 0), (-1, -1), 0.6, BORDER_GRAY),
                ("LEFTPADDING", (0, 0), (-1, -1), 8),
                ("RIGHTPADDING", (0, 0), (-1, -1), 8),
                ("TOPPADDING", (0, 0), (-1, -1), 6),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 6),
            ]
        )
    )
    story.append(cust_table)
    story.append(Spacer(1, 10))

    # ------------------------------------------------------------------
    # 3. Line Items Table
    # ------------------------------------------------------------------
    col_widths = [8 * mm, 22 * mm, 64 * mm, 16 * mm, 22 * mm, 14 * mm, 16 * mm, 20 * mm]
    table_data = [
        [
            Paragraph("<b>#</b>", style_cell),
            Paragraph("<b>SKU</b>", style_cell),
            Paragraph("<b>Description</b>", style_cell),
            Paragraph("<b>Qty / Unit</b>", style_cell),
            Paragraph("<b>Rate</b>", style_cell),
            Paragraph("<b>GST %</b>", style_cell),
            Paragraph("<b>GST Amt</b>", style_cell),
            Paragraph("<b>Total</b>", style_cell),
        ]
    ]

    for item in quotation.items:
        desc_html = f"<b>{_esc(item.product_name)}</b>"
        if item.description:
            desc_html += f"<br/><font size='7' color='#475569'>{_esc(item.description[:140])}</font>"
        qty_str = f"{Decimal(str(item.quantity)).normalize():f} {_esc(item.unit)}"

        table_data.append(
            [
                Paragraph(str(item.line_number), style_cell),
                Paragraph(_esc(item.sku or "—"), style_cell),
                Paragraph(desc_html, style_cell),
                Paragraph(qty_str, style_cell),
                Paragraph(_fmt_money(item.unit_price, quotation.currency), style_cell),
                Paragraph(f"{Decimal(str(item.gst_rate)):.1f}%", style_cell),
                Paragraph(_fmt_money(item.gst_amount, quotation.currency), style_cell),
                Paragraph(_fmt_money(item.line_total, quotation.currency), style_cell_bold),
            ]
        )

    items_table = Table(table_data, colWidths=col_widths, repeatRows=1)
    items_table.setStyle(
        TableStyle(
            [
                ("BACKGROUND", (0, 0), (-1, 0), NAVY),
                ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
                ("VALIGN", (0, 0), (-1, -1), "TOP"),
                ("GRID", (0, 0), (-1, -1), 0.4, BORDER_GRAY),
                ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, LIGHT_BG]),
                ("TOPPADDING", (0, 0), (-1, -1), 5),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 5),
                ("LEFTPADDING", (0, 0), (-1, -1), 4),
                ("RIGHTPADDING", (0, 0), (-1, -1), 4),
            ]
        )
    )
    # Set header text color to white explicitly on Paragraph styles via table style isn't enough for Paragraphs,
    # so rebuild header row with white text style cleanly:
    header_style = ParagraphStyle("QPHeaderCell", parent=style_cell_bold, textColor=colors.white)
    table_data[0] = [
        Paragraph("#", header_style),
        Paragraph("SKU", header_style),
        Paragraph("Description", header_style),
        Paragraph("Qty / Unit", header_style),
        Paragraph("Rate", header_style),
        Paragraph("GST %", header_style),
        Paragraph("GST Amt", header_style),
        Paragraph("Total", header_style),
    ]
    items_table = Table(table_data, colWidths=col_widths, repeatRows=1)
    items_table.setStyle(
        TableStyle(
            [
                ("BACKGROUND", (0, 0), (-1, 0), NAVY),
                ("VALIGN", (0, 0), (-1, -1), "TOP"),
                ("GRID", (0, 0), (-1, -1), 0.4, BORDER_GRAY),
                ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, LIGHT_BG]),
                ("TOPPADDING", (0, 0), (-1, -1), 5),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 5),
                ("LEFTPADDING", (0, 0), (-1, -1), 4),
                ("RIGHTPADDING", (0, 0), (-1, -1), 4),
            ]
        )
    )
    story.append(items_table)
    story.append(Spacer(1, 10))

    # ------------------------------------------------------------------
    # 4. Totals Summary Box (Right-aligned)
    # ------------------------------------------------------------------
    totals_rows = [
        ["Subtotal", _fmt_money(quotation.subtotal, quotation.currency)],
    ]
    if Decimal(str(quotation.discount_amount or 0)) > 0:
        totals_rows.append(
            [
                f"Discount ({Decimal(str(quotation.discount_percent)):.2f}%)",
                f"- {_fmt_money(quotation.discount_amount, quotation.currency)}",
            ]
        )
    totals_rows.extend(
        [
            ["Taxable Amount", _fmt_money(quotation.taxable_amount, quotation.currency)],
            ["Total GST", _fmt_money(quotation.gst_amount, quotation.currency)],
        ]
    )
    if Decimal(str(quotation.additional_charges or 0)) > 0:
        totals_rows.append(
            ["Additional Charges", _fmt_money(quotation.additional_charges, quotation.currency)]
        )
    totals_rows.append(["Grand Total", _fmt_money(quotation.grand_total, quotation.currency)])

    totals_table = Table(totals_rows, colWidths=[42 * mm, 36 * mm])
    totals_table.setStyle(
        TableStyle(
            [
                ("ALIGN", (1, 0), (1, -1), "RIGHT"),
                ("FONTNAME", (0, 0), (-1, -2), "Helvetica"),
                ("FONTSIZE", (0, 0), (-1, -2), 8.5),
                ("FONTNAME", (0, -1), (-1, -1), "Helvetica-Bold"),
                ("FONTSIZE", (0, -1), (-1, -1), 10),
                ("BACKGROUND", (0, -1), (-1, -1), NAVY),
                ("TEXTCOLOR", (0, -1), (-1, -1), colors.white),
                ("BOX", (0, 0), (-1, -1), 0.6, BORDER_GRAY),
                ("INNERGRID", (0, 0), (-1, -2), 0.3, BORDER_GRAY),
                ("TOPPADDING", (0, 0), (-1, -1), 5),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 5),
                ("LEFTPADDING", (0, 0), (-1, -1), 6),
                ("RIGHTPADDING", (0, 0), (-1, -1), 6),
            ]
        )
    )

    wrapper_totals = Table([["", totals_table]], colWidths=[104 * mm, 78 * mm])
    wrapper_totals.setStyle(TableStyle([("LEFTPADDING", (0, 0), (-1, -1), 0), ("RIGHTPADDING", (0, 0), (-1, -1), 0)]))
    story.append(wrapper_totals)
    story.append(Spacer(1, 12))

    # ------------------------------------------------------------------
    # 5. Terms & Conditions + Signatory
    # ------------------------------------------------------------------
    if quotation.notes:
        story.append(Paragraph("Commercial Notes", style_section))
        story.append(Paragraph(_esc(quotation.notes), style_sub))
        story.append(Spacer(1, 6))

    if quotation.terms_and_conditions:
        story.append(Paragraph("Terms & Conditions", style_section))
        story.append(Paragraph(_esc(quotation.terms_and_conditions), style_sub))
        story.append(Spacer(1, 14))

    story.append(Paragraph(f"For <b>{_esc(company.name)}</b>", style_sub))
    story.append(Spacer(1, 14))
    story.append(Paragraph("Authorized Signatory (Generated via QuotePilot AI)", style_sub))

    doc.build(story)
    return str(pdf_path)
