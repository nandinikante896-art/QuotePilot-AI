"""
QuotePilot AI - Phase 1 Streamlit Frontend

Enterprise B2B SaaS interface connected to the FastAPI backend.
Run locally from project root:
    streamlit run frontend/app.py
"""

from __future__ import annotations

import html
import sys
from datetime import datetime
from pathlib import Path
from typing import Any, Dict, Optional

# Ensure project root is importable regardless of current working directory
PROJECT_ROOT = Path(__file__).resolve().parent.parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

import pandas as pd
import plotly.graph_objects as go
import streamlit as st
from dotenv import load_dotenv

load_dotenv(PROJECT_ROOT / ".env")

from frontend.api_client import APIError, QuotePilotClient
from frontend.styles import CUSTOM_CSS

st.set_page_config(
    page_title="QuotePilot AI — Quotation & RFP Automation",
    page_icon="⚡",
    layout="wide",
    initial_sidebar_state="expanded",
)

# Apply custom enterprise SaaS theme
st.markdown(CUSTOM_CSS, unsafe_allow_html=True)

client = QuotePilotClient()


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def _init_session_state() -> None:
    defaults = {
        "auth_token": None,
        "user": None,
        "company": None,
        "active_page": "Dashboard",
    }
    for key, value in defaults.items():
        if key not in st.session_state:
            st.session_state[key] = value


def _format_currency(value: float, currency: str = "INR") -> str:
    symbol = "₹" if currency.upper() == "INR" else f"{currency.upper()} "
    return f"{symbol}{value:,.2f}"


def _format_timestamp(iso_str: str) -> str:
    try:
        dt = datetime.fromisoformat(iso_str.replace("Z", "+00:00"))
        return dt.strftime("%d %b %Y, %H:%M UTC")
    except (ValueError, AttributeError):
        return str(iso_str)


def _logout() -> None:
    st.session_state["auth_token"] = None
    st.session_state["user"] = None
    st.session_state["company"] = None
    st.rerun()


def _fetch_health_safe() -> Optional[Dict[str, Any]]:
    try:
        return client.get_health()
    except APIError:
        return None


def _kpi_card(
    label: str,
    value: str,
    footnote: str,
    accent_class: str = "qp-accent-blue",
    icon: str = "◆",
    icon_class: str = "qp-icon-blue",
) -> str:
    return (
        f'<div class="qp-kpi-card {accent_class}">'
        f'<div class="qp-kpi-top">'
        f'<div class="qp-kpi-label">{html.escape(label)}</div>'
        f'<div class="qp-kpi-icon {icon_class}">{html.escape(icon)}</div>'
        f'</div>'
        f'<div class="qp-kpi-value">{html.escape(value)}</div>'
        f'<div class="qp-kpi-foot">{html.escape(footnote)}</div>'
        f"</div>"
    )


def _empty_state(title: str, description: str, icon: str = "📊") -> str:
    return (
        f'<div class="qp-empty">'
        f'<div class="qp-empty-badge">{html.escape(icon)}</div>'
        f'<div class="qp-empty-title">{html.escape(title)}</div>'
        f'<div class="qp-empty-desc">{html.escape(description)}</div>'
        f"</div>"
    )


# ---------------------------------------------------------------------------
# Authentication View (Login / Register)
# ---------------------------------------------------------------------------

def render_auth_page(health: Optional[Dict[str, Any]]) -> None:
    st.markdown("<div style='height: 1.5rem;'></div>", unsafe_allow_html=True)

    col_hero, col_spacer, col_form = st.columns([1.1, 0.08, 1.0])

    with col_hero:
        ai_badge = (
            health["ai_mode"]
            if health
            else "Backend Offline — Start FastAPI First"
        )
        badge_class = "qp-pill-blue" if health else "qp-pill-amber"
        st.markdown(
            f"""
            <div class="qp-login-hero">
                <div class="qp-brand" style="padding-top:0;">
                    <div class="qp-brand-icon">QP</div>
                    <div>
                        <div class="qp-brand-title" style="font-size:1.25rem;">QuotePilot AI</div>
                        <div class="qp-brand-sub">Quotation &amp; RFP Automation Platform</div>
                    </div>
                </div>
                <h2>Convert customer inquiries into accurate, approval-ready quotations.</h2>
                <p>
                    Built for electrical suppliers, MEP contractors, and B2B distributors.
                    AI assists with structured extraction and product matching while deterministic
                    Python logic calculates prices, discounts, and GST—keeping humans in control
                    of final approval.
                </p>
                <div class="qp-login-feature">
                    <span class="qp-dot"></span>
                    <span><strong>Deterministic pricing:</strong> LLMs never invent prices, GST rates, discounts, or stock status.</span>
                </div>
                <div class="qp-login-feature">
                    <span class="qp-dot"></span>
                    <span><strong>Human-in-the-loop:</strong> Review, edit, and approve every quotation before release.</span>
                </div>
                <div class="qp-login-feature">
                    <span class="qp-dot"></span>
                    <span><strong>Full audit trail:</strong> SQLAlchemy database designed for seamless SQLite → PostgreSQL migration.</span>
                </div>
                <div style="margin-top: 1.5rem;">
                    <span class="qp-pill {badge_class}">{html.escape(ai_badge)}</span>
                </div>
            </div>
            """,
            unsafe_allow_html=True,
        )

    with col_form:
        if not health:
            st.warning(
                "The FastAPI backend is not reachable right now. Start it in a terminal:\n\n"
                "`uvicorn backend.main:app --reload --host 127.0.0.1 --port 8000`"
            )

        tab_login, tab_register = st.tabs(["Sign In", "Create Workspace Account"])

        with tab_login:
            with st.form("login_form", clear_on_submit=False):
                st.markdown("#### Sign in to your workspace")
                email = st.text_input("Work Email", placeholder="demo@quotepilot.local")
                password = st.text_input("Password", type="password", placeholder="Enter password")
                submitted = st.form_submit_button("Sign In", type="primary", width="stretch")

            if submitted:
                if not email.strip() or not password:
                    st.error("Please enter both email and password.")
                else:
                    with st.spinner("Authenticating..."):
                        try:
                            data = client.login(email=email.strip(), password=password)
                            st.session_state["auth_token"] = data["access_token"]
                            st.session_state["user"] = data["user"]
                            st.session_state["company"] = data["company"]
                            st.success("Signed in successfully.")
                            st.rerun()
                        except APIError as exc:
                            st.error(exc.message)

            if health and health.get("demo_mode_enabled"):
                st.info(
                    "**Local Demo Account (Fictional Workspace):**\n"
                    "Use the `DEMO_USER_EMAIL` and `DEMO_USER_PASSWORD` configured in your `.env` "
                    "(defaults in `.env.example`: `demo@quotepilot.local` / `DemoPass@2026`). "
                    "You can also register your own account in the next tab."
                )

        with tab_register:
            with st.form("register_form", clear_on_submit=False):
                st.markdown("#### Create a new account")
                full_name = st.text_input("Full Name", placeholder="Aarav Mehta")
                company_name = st.text_input(
                    "Company Name (optional)",
                    placeholder="Shree Electricals & Controls Pvt. Ltd.",
                )
                reg_email = st.text_input("Email Address", placeholder="you@company.com")
                reg_password = st.text_input(
                    "Password (min. 8 characters)",
                    type="password",
                    placeholder="Choose a strong password",
                )
                reg_submitted = st.form_submit_button(
                    "Create Account", type="primary", width="stretch"
                )

            if reg_submitted:
                if not full_name.strip() or not reg_email.strip() or len(reg_password) < 8:
                    st.error("Provide your full name, a valid email, and a password of at least 8 characters.")
                else:
                    with st.spinner("Creating workspace account..."):
                        try:
                            data = client.register(
                                full_name=full_name.strip(),
                                email=reg_email.strip(),
                                password=reg_password,
                                company_name=company_name.strip() or None,
                            )
                            st.session_state["auth_token"] = data["access_token"]
                            st.session_state["user"] = data["user"]
                            st.session_state["company"] = data["company"]
                            st.success("Workspace account created!")
                            st.rerun()
                        except APIError as exc:
                            st.error(exc.message)

    st.caption(
        "Phase 1 MVP • Authentication uses salted PBKDF2 password hashes and signed bearer tokens. "
        "Not audited for public production deployment without HTTPS and further hardening."
    )


# ---------------------------------------------------------------------------
# Sidebar Navigation
# ---------------------------------------------------------------------------

def render_sidebar(user: Dict[str, Any], company: Dict[str, Any], health: Optional[Dict[str, Any]]) -> str:
    with st.sidebar:
        st.markdown(
            """
            <div class="qp-brand">
                <div class="qp-brand-icon">QP</div>
                <div>
                    <div class="qp-brand-title">QuotePilot AI</div>
                    <div class="qp-brand-sub">Phase 7 • Approval &amp; History</div>
                </div>
            </div>
            """,
            unsafe_allow_html=True,
        )

        demo_tag = " • DEMO" if company.get("is_demo") else ""
        st.markdown(
            f"""
            <div class="qp-user-card">
                <div class="qp-user-name">{html.escape(user.get('full_name', 'User'))}</div>
                <div class="qp-user-meta">{html.escape(company.get('name', 'Workspace'))}{demo_tag}</div>
                <div class="qp-user-meta" style="color:#93C5FD !important;">Role: {html.escape(user.get('role', 'user').title())}</div>
            </div>
            """,
            unsafe_allow_html=True,
        )

        page = st.radio(
            "Navigation",
            options=[
                "Dashboard",
                "Inquiries",
                "AI Extraction & Matching",
                "Pricing & Quote Builder",
                "Approval Center",
                "Quotation History",
                "Product Catalog",
                "Customers",
                "System Status & Roadmap",
                "Workspace Settings",
            ],
            label_visibility="collapsed",
        )

        st.markdown("<hr />", unsafe_allow_html=True)

        if health:
            mode_short = "LLM Active" if health.get("llm_configured") else "Demo Rule-Based Mode"
            db_label = f"DB: {health.get('database_dialect', 'sqlite').upper()} Connected"
            st.markdown(
                f"""
                <div style="font-size:0.78rem; color:#CBD5E1; line-height:1.6; padding: 0 0.25rem;">
                    <div><strong style="color:#86EFAC;">●</strong> API Online ({html.escape(health.get('version', ''))})</div>
                    <div><strong style="color:#86EFAC;">●</strong> {html.escape(db_label)}</div>
                    <div><strong style="color:#93C5FD;">●</strong> {html.escape(mode_short)}</div>
                </div>
                """,
                unsafe_allow_html=True,
            )
        else:
            st.markdown(
                "<div style='font-size:0.78rem; color:#FCA5A5;'>● API Unreachable</div>",
                unsafe_allow_html=True,
            )

        st.markdown("<div style='height: 1rem;'></div>", unsafe_allow_html=True)
        if st.button("Sign Out", width="stretch"):
            _logout()

    return page


# ---------------------------------------------------------------------------
# Page 1: Dashboard
# ---------------------------------------------------------------------------

def render_dashboard_page(
    summary: Dict[str, Any],
    company: Dict[str, Any],
    health: Optional[Dict[str, Any]],
) -> None:
    currency = summary.get("currency", "INR")
    ai_mode = health.get("ai_mode", "Demo Rule-Based Mode") if health else "API Offline"
    badge_cls = "qp-pill-green" if (health and health.get("llm_configured")) else "qp-pill-blue"

    head_left, head_right = st.columns([3.2, 1.3], vertical_alignment="center")
    with head_left:
        demo_pill = (
            ' <span class="qp-pill qp-pill-amber" style="margin-left:6px;">Fictional Demo Workspace</span>'
            if company.get("is_demo")
            else ""
        )
        st.markdown(
            (
                '<div style="margin-bottom:0.25rem;">'
                '<h1 class="qp-page-title">Executive Dashboard</h1>'
                '<div class="qp-page-subtitle">'
                f'Live quotation metrics and activity for <strong>{html.escape(company.get("name", "Workspace"))}</strong>'
                f'{demo_pill}'
                '</div>'
                '</div>'
            ),
            unsafe_allow_html=True,
        )
    with head_right:
        st.markdown(
            f'<div style="text-align:right; margin-bottom:0.45rem;"><span class="qp-pill {badge_cls}">{html.escape(ai_mode)}</span></div>',
            unsafe_allow_html=True,
        )
        if st.button("↻ Refresh Data", width="stretch"):
            st.rerun()

    st.markdown("<div style='height: 0.4rem;'></div>", unsafe_allow_html=True)

    # Primary KPI Row
    c1, c2, c3, c4 = st.columns(4)
    with c1:
        st.markdown(
            _kpi_card(
                "Total Quotations",
                str(summary["total_quotations"]),
                "All recorded quotations in workspace",
                "qp-accent-navy",
                icon="📄",
                icon_class="qp-icon-navy",
            ),
            unsafe_allow_html=True,
        )
    with c2:
        st.markdown(
            _kpi_card(
                "Draft Quotations",
                str(summary["draft_quotations"]),
                "In preparation before review",
                "qp-accent-blue",
                icon="✏️",
                icon_class="qp-icon-blue",
            ),
            unsafe_allow_html=True,
        )
    with c3:
        st.markdown(
            _kpi_card(
                "Pending Approvals",
                str(summary["pending_approvals"]),
                "Awaiting human sign-off",
                "qp-accent-amber",
                icon="⏳",
                icon_class="qp-icon-amber",
            ),
            unsafe_allow_html=True,
        )
    with c4:
        st.markdown(
            _kpi_card(
                "Approved Quotations",
                str(summary["approved_quotations"]),
                "Signed off by reviewer",
                "qp-accent-emerald",
                icon="✓",
                icon_class="qp-icon-emerald",
            ),
            unsafe_allow_html=True,
        )

    st.markdown("<div style='height: 0.85rem;'></div>", unsafe_allow_html=True)

    # Secondary KPI Row
    s1, s2, s3 = st.columns(3)
    with s1:
        st.markdown(
            _kpi_card(
                "Estimated Quotation Value",
                _format_currency(summary["estimated_quotation_value"], currency),
                "Active pipeline (excludes rejected quotes)",
                "qp-accent-navy",
                icon="₹",
                icon_class="qp-icon-navy",
            ),
            unsafe_allow_html=True,
        )
    with s2:
        avg_time = summary.get("avg_processing_time_seconds")
        avg_display = f"{avg_time:.2f} s" if avg_time is not None else "—"
        avg_foot = (
            "Average extraction time across inquiries"
            if avg_time is not None
            else "No inquiries processed yet (Phase 3–4)"
        )
        st.markdown(
            _kpi_card(
                "Avg Processing Time",
                avg_display,
                avg_foot,
                "qp-accent-blue",
                icon="⚡",
                icon_class="qp-icon-blue",
            ),
            unsafe_allow_html=True,
        )
    with s3:
        st.markdown(
            _kpi_card(
                "Catalog & Customers",
                f"{summary['total_products']} / {summary['total_customers']}",
                "Active products / customer profiles (Phase 2)",
                "qp-accent-blue",
                icon="📦",
                icon_class="qp-icon-blue",
            ),
            unsafe_allow_html=True,
        )

    st.markdown("<div style='height: 1rem;'></div>", unsafe_allow_html=True)

    # Charts Row
    chart_left, chart_right = st.columns(2)

    with chart_left:
        with st.container(border=True):
            st.markdown(
                '<div class="qp-card-title">Quotation Status Distribution</div>'
                '<div class="qp-card-sub">Breakdown of quotations by current workflow status</div>',
                unsafe_allow_html=True,
            )
            breakdown = summary.get("status_breakdown", {})
            if sum(breakdown.values()) == 0:
                st.markdown(
                    _empty_state(
                        "No quotations recorded yet",
                        "Phase 1 starts with an honest empty database. Synthetic electrical/MEP demo data "
                        "will be added in Phase 2, and full inquiry-to-quote generation in Phases 3–6.",
                    ),
                    unsafe_allow_html=True,
                )
            else:
                labels = [k.replace("_", " ").title() for k in breakdown.keys()]
                values = list(breakdown.values())
                colors = ["#64748B", "#D97706", "#059669", "#DC2626", "#2563EB"]
                fig = go.Figure(
                    data=[
                        go.Bar(
                            x=labels,
                            y=values,
                            marker_color=colors[: len(labels)],
                            text=values,
                            textposition="auto",
                        )
                    ]
                )
                fig.update_layout(
                    height=260,
                    margin=dict(l=16, r=16, t=12, b=16),
                    paper_bgcolor="rgba(0,0,0,0)",
                    plot_bgcolor="rgba(0,0,0,0)",
                    yaxis=dict(gridcolor="#E2E8F0", title="Count", dtick=1),
                    xaxis=dict(title=""),
                )
                st.plotly_chart(fig, width="stretch")

    with chart_right:
        with st.container(border=True):
            st.markdown(
                '<div class="qp-card-title">Monthly Quotation Volume</div>'
                '<div class="qp-card-sub">Historical quotation count and value trends</div>',
                unsafe_allow_html=True,
            )
            monthly = summary.get("monthly_volume", [])
            if not monthly:
                st.markdown(
                    _empty_state(
                        "Trend chart awaiting quotation history",
                        "Once quotations are created and saved, monthly volume and total value trends "
                        "will render here automatically from the database.",
                    ),
                    unsafe_allow_html=True,
                )
            else:
                df_monthly = pd.DataFrame(monthly)
                fig = go.Figure()
                fig.add_trace(
                    go.Scatter(
                        x=df_monthly["month"],
                        y=df_monthly["total_value"],
                        mode="lines+markers",
                        name=f"Value ({currency})",
                        line=dict(color="#2563EB", width=3),
                        marker=dict(size=7),
                    )
                )
                fig.update_layout(
                    height=260,
                    margin=dict(l=16, r=16, t=12, b=16),
                    paper_bgcolor="rgba(0,0,0,0)",
                    plot_bgcolor="rgba(0,0,0,0)",
                    yaxis=dict(gridcolor="#E2E8F0", title=f"Value ({currency})"),
                    xaxis=dict(title="Month"),
                )
                st.plotly_chart(fig, width="stretch")

    st.markdown("<div style='height: 0.75rem;'></div>", unsafe_allow_html=True)

    # Bottom Row: Recent Activity + Database Schema Snapshot
    act_col, db_col = st.columns([1.4, 1.0])

    with act_col:
        with st.container(border=True):
            st.markdown(
                '<div class="qp-card-title">Recent Audit Activity</div>'
                '<div class="qp-card-sub">Live entries from the append-only audit_logs table</div>',
                unsafe_allow_html=True,
            )
            activity = summary.get("recent_activity", [])
            if not activity:
                st.markdown(
                    _empty_state("No activity logged yet", "User actions and workflow events will appear here."),
                    unsafe_allow_html=True,
                )
            else:
                rows_html = []
                for item in activity[:8]:
                    entity_tag = html.escape(item.get("entity_type", "system").upper())
                    rows_html.append(
                        '<div class="qp-activity-row">'
                        '<div class="qp-activity-head">'
                        f'<div class="qp-activity-action">{html.escape(item.get("action", "").replace("_", " ").title())}</div>'
                        f'<span class="qp-activity-tag">{entity_tag}</span>'
                        '</div>'
                        f'<div class="qp-activity-detail">{html.escape(item.get("details") or "No details recorded.")}</div>'
                        f'<div class="qp-activity-meta">By {html.escape(item.get("actor_name") or "System")} • {html.escape(_format_timestamp(item.get("created_at", "")))}</div>'
                        '</div>'
                    )
                st.markdown("".join(rows_html), unsafe_allow_html=True)

    with db_col:
        with st.container(border=True):
            st.markdown(
                '<div class="qp-card-title">Database Readiness (10 Tables)</div>'
                '<div class="qp-card-sub">Live row counts verified via SQLAlchemy ORM</div>',
                unsafe_allow_html=True,
            )
            table_counts = summary.get("table_counts", {})
            if table_counts:
                df_tables = pd.DataFrame(
                    [{"Table": name, "Rows": count} for name, count in table_counts.items()]
                )
                st.dataframe(df_tables, width="stretch", hide_index=True, height=388)


# ---------------------------------------------------------------------------
# Page 2: Inquiries (Phase 3)
# ---------------------------------------------------------------------------

def render_inquiries_page(token: str) -> None:
    st.markdown(
        (
            '<div style="margin-bottom:0.5rem;">'
            '<h1 class="qp-page-title">Customer Inquiries</h1>'
            '<div class="qp-page-subtitle">'
            'Upload customer RFQs (PDF, DOCX, XLSX, TXT) or enter inquiry text manually, then review extracted text.'
            '</div>'
            '</div>'
        ),
        unsafe_allow_html=True,
    )

    try:
        customers = client.list_customers(token)
    except APIError:
        customers = []

    customer_choices = {"(No customer selected)": None}
    for cust in customers:
        customer_choices[cust["name"]] = cust["id"]

    tab_upload, tab_manual, tab_inbox = st.tabs(
        ["📄 Upload Document", "✍️ Manual Entry", "📥 Inquiry Inbox & Text Inspector"]
    )

    with tab_upload:
        with st.container(border=True):
            st.markdown(
                '<div class="qp-card-title">Upload Customer RFQ Document</div>'
                '<div class="qp-card-sub">Supported formats: PDF, DOCX, XLSX, TXT (never executed; stored privately)</div>',
                unsafe_allow_html=True,
            )
            sel_cust_up = st.selectbox(
                "Customer (optional)",
                options=list(customer_choices.keys()),
                key="upload_cust_select",
            )
            uploaded_file = st.file_uploader(
                "Choose inquiry document",
                type=["pdf", "docx", "xlsx", "txt"],
            )
            if uploaded_file is not None:
                if st.button("Extract & Save Inquiry", type="primary"):
                    with st.spinner("Extracting document text..."):
                        try:
                            created = client.upload_inquiry(
                                token,
                                uploaded_file.name,
                                uploaded_file.getvalue(),
                                customer_id=customer_choices[sel_cust_up],
                            )
                            st.success(
                                f"Inquiry {created['inquiry_number']} saved "
                                f"({created['source_type'].upper()}, {created.get('processing_time_ms', 0)} ms)."
                            )
                            with st.expander("Preview Extracted Text", expanded=True):
                                st.text(created.get("raw_text") or "")
                        except APIError as exc:
                            st.error(exc.message)

    with tab_manual:
        with st.container(border=True):
            st.markdown(
                '<div class="qp-card-title">Enter Customer Inquiry Manually</div>'
                '<div class="qp-card-sub">Paste an email, WhatsApp list, or tender items directly</div>',
                unsafe_allow_html=True,
            )
            with st.form("manual_inquiry_form", clear_on_submit=True):
                sel_cust_man = st.selectbox(
                    "Customer (optional)",
                    options=list(customer_choices.keys()),
                    key="manual_cust_select",
                )
                raw_text = st.text_area(
                    "Inquiry / Product Requirements *",
                    height=180,
                    placeholder=(
                        "Example:\n"
                        "1. 16A Single Pole MCB C-Curve - 30 Nos\n"
                        "2. 2.5 sq.mm FR PVC Copper Wire (90m Coil) - 15 Coils\n"
                        "3. 36W 2x2 LED Panel Light - 20 Nos"
                    ),
                )
                m1, m2 = st.columns(2)
                delivery_req = m1.text_input("Delivery Requirements", placeholder="e.g. Deliver within 5 days to Pune site")
                install_req = m2.text_input("Installation Requirements", placeholder="e.g. Supply only / Supervision required")
                add_notes = st.text_input("Additional Instructions", placeholder="e.g. Quote validity 30 days, GST extra")
                man_sub = st.form_submit_button("Save Manual Inquiry", type="primary", width="stretch")

            if man_sub:
                if len(raw_text.strip()) < 5:
                    st.error("Please enter at least 5 characters of inquiry text.")
                else:
                    try:
                        created = client.create_manual_inquiry(
                            token,
                            {
                                "customer_id": customer_choices[sel_cust_man],
                                "raw_text": raw_text.strip(),
                                "delivery_requirements": delivery_req.strip() or None,
                                "installation_requirements": install_req.strip() or None,
                                "additional_instructions": add_notes.strip() or None,
                            },
                        )
                        st.success(f"Saved manual inquiry {created['inquiry_number']}!")
                    except APIError as exc:
                        st.error(exc.message)

    with tab_inbox:
        try:
            inquiries = client.list_inquiries(token)
        except APIError as exc:
            st.error(exc.message)
            return

        with st.container(border=True):
            st.markdown(
                f'<div class="qp-card-title">Saved Inquiries ({len(inquiries)})</div>'
                '<div class="qp-card-sub">Inspect and correct extracted text before Phase 4 AI item extraction</div>',
                unsafe_allow_html=True,
            )
            if not inquiries:
                st.markdown(
                    _empty_state(
                        "No inquiries received yet",
                        "Upload a PDF/DOCX/XLSX/TXT file, enter one manually, or load demo data from Product Catalog.",
                        icon="📥",
                    ),
                    unsafe_allow_html=True,
                )
            else:
                df_inq = pd.DataFrame(
                    [
                        {
                            "Inquiry #": i["inquiry_number"],
                            "Customer": i.get("customer_name") or "—",
                            "Source": i["source_type"].upper(),
                            "Filename": i.get("original_filename") or "Manual Entry",
                            "Status": i["status"].replace("_", " ").title(),
                            "Parse (ms)": i.get("processing_time_ms") if i.get("processing_time_ms") is not None else "—",
                            "Demo": "Fictional" if i["is_demo"] else "Live",
                        }
                        for i in inquiries
                    ]
                )
                st.dataframe(df_inq, width="stretch", hide_index=True)

                st.markdown("<div style='height: 0.6rem;'></div>", unsafe_allow_html=True)
                options = {
                    f"{i['inquiry_number']} — {i.get('original_filename') or 'Manual'} ({i.get('customer_name') or 'Unassigned'})": i
                    for i in inquiries
                }
                chosen_label = st.selectbox("Select inquiry to inspect or edit", options=list(options.keys()))
                chosen = options[chosen_label]

                with st.form("edit_inquiry_form"):
                    edit_text = st.text_area(
                        "Extracted Raw Text",
                        value=chosen.get("raw_text") or "",
                        height=210,
                    )
                    e1, e2 = st.columns(2)
                    edit_deliv = e1.text_input(
                        "Delivery Requirements",
                        value=chosen.get("delivery_requirements") or "",
                    )
                    edit_inst = e2.text_input(
                        "Installation Requirements",
                        value=chosen.get("installation_requirements") or "",
                    )
                    edit_notes = st.text_input(
                        "Additional Instructions",
                        value=chosen.get("additional_instructions") or "",
                    )
                    save_inq = st.form_submit_button("Save Corrections", type="primary", width="stretch")

                if save_inq:
                    try:
                        client.update_inquiry(
                            token,
                            chosen["id"],
                            {
                                "raw_text": edit_text.strip(),
                                "delivery_requirements": edit_deliv.strip() or None,
                                "installation_requirements": edit_inst.strip() or None,
                                "additional_instructions": edit_notes.strip() or None,
                            },
                        )
                        st.success(f"Updated {chosen['inquiry_number']}.")
                        st.rerun()
                    except APIError as exc:
                        st.error(exc.message)


# ---------------------------------------------------------------------------
# Page 3: AI Extraction & Product Matching (Phase 4)
# ---------------------------------------------------------------------------

def render_extraction_page(token: str, company: Dict[str, Any], health: Optional[Dict[str, Any]]) -> None:
    currency = company.get("default_currency", "INR")
    ai_mode = health.get("ai_mode", "Demo Rule-Based Mode") if health else "Demo Mode"
    badge_cls = "qp-pill-green" if (health and health.get("llm_configured")) else "qp-pill-blue"

    head_left, head_right = st.columns([3.0, 1.5], vertical_alignment="center")
    with head_left:
        st.markdown(
            (
                '<div style="margin-bottom:0.25rem;">'
                '<h1 class="qp-page-title">AI Extraction &amp; Product Matching</h1>'
                '<div class="qp-page-subtitle">'
                'Extract structured requirements and match against your catalog. Low-confidence matches require human confirmation.'
                '</div>'
                '</div>'
            ),
            unsafe_allow_html=True,
        )
    with head_right:
        st.markdown(
            f'<div style="text-align:right;"><span class="qp-pill {badge_cls}">{html.escape(ai_mode)}</span></div>',
            unsafe_allow_html=True,
        )

    try:
        inquiries = client.list_inquiries(token)
        catalog_products = client.list_products(token)
    except APIError as exc:
        st.error(exc.message)
        return

    if not inquiries:
        st.markdown(
            _empty_state(
                "No inquiries available to extract",
                "Upload an inquiry under 'Inquiries' or load the fictional demo dataset from 'Product Catalog' first.",
                icon="🤖",
            ),
            unsafe_allow_html=True,
        )
        return

    inq_map = {
        f"{i['inquiry_number']} — {i.get('original_filename') or 'Manual'} ({i.get('customer_name') or 'Unassigned'}) [{i['status']}]": i
        for i in inquiries
    }

    sel_col, btn_col = st.columns([3.0, 1.2], vertical_alignment="bottom")
    with sel_col:
        selected_inq_label = st.selectbox("Select Customer Inquiry", options=list(inq_map.keys()))
        selected_inq = inq_map[selected_inq_label]
    with btn_col:
        run_extract = st.button("⚡ Extract & Match", type="primary", width="stretch")

    if not catalog_products:
        st.warning(
            "Your product catalog is currently empty. Go to **Product Catalog** and click **Load Demo Data** "
            "(or add products) so items can match against real SKUs."
        )

    if run_extract:
        with st.spinner("Extracting requirements and matching catalog SKUs..."):
            try:
                client.extract_inquiry(token, selected_inq["id"])
                st.success("Extraction and fuzzy catalog matching completed!")
                st.rerun()
            except APIError as exc:
                st.error(exc.message)

    try:
        result = client.get_inquiry_items(token, selected_inq["id"])
    except APIError as exc:
        st.error(exc.message)
        return

    items = result.get("items", [])
    inq_info = result["inquiry"]

    if not items:
        with st.container(border=True):
            st.markdown(
                _empty_state(
                    "Not extracted yet",
                    "Click '⚡ Extract & Match' above to parse line items, quantities, delivery/installation "
                    "instructions, and match them with your product catalog.",
                    icon="🔍",
                ),
                unsafe_allow_html=True,
            )
        return

    # Summary strip
    k1, k2, k3, k4 = st.columns(4)
    k1.markdown(_kpi_card("Extracted Items", str(result["total_items"]), "Parsed from inquiry", "qp-accent-navy", "📋", "qp-icon-navy"), unsafe_allow_html=True)
    k2.markdown(_kpi_card("High / Confirmed", str(result["high_confidence_count"]), "Ready for pricing", "qp-accent-emerald", "✓", "qp-icon-emerald"), unsafe_allow_html=True)
    k3.markdown(_kpi_card("Needs Review", str(result["needs_review_count"]), "45–74% confidence (verify)", "qp-accent-amber", "⚠", "qp-icon-amber"), unsafe_allow_html=True)
    k4.markdown(_kpi_card("Unmatched", str(result["unmatched_count"]), "<45% or no catalog match", "qp-accent-blue", "?", "qp-icon-blue"), unsafe_allow_html=True)

    st.markdown("<div style='height: 0.75rem;'></div>", unsafe_allow_html=True)

    # Commercial / instruction notes extracted
    with st.container(border=True):
        st.markdown(
            '<div class="qp-card-title">Extracted Instructions &amp; Notes</div>'
            f'<div class="qp-card-sub">Mode: {html.escape(inq_info.get("extraction_mode", ""))} • Processing time: {inq_info.get("processing_time_ms") or "—"} ms</div>',
            unsafe_allow_html=True,
        )
        n1, n2, n3 = st.columns(3)
        n1.markdown(f"**Delivery:** {inq_info.get('delivery_requirements') or 'Not specified'}")
        n2.markdown(f"**Installation:** {inq_info.get('installation_requirements') or 'Not specified'}")
        n3.markdown(f"**Additional Notes:** {inq_info.get('additional_instructions') or 'None'}")

    st.markdown("<div style='height: 0.75rem;'></div>", unsafe_allow_html=True)

    # Full catalog fallback map for manual overrides
    full_catalog_choices: Dict[str, Optional[int]] = {"— Unmatched (No Catalog Item) —": None}
    for p in catalog_products:
        full_catalog_choices[f"{p['sku']} | {p['name']} ({currency} {p['unit_price']:,.2f})"] = p["id"]

    status_pill_map = {
        "high_confidence": ("qp-pill-green", "High Confidence"),
        "confirmed": ("qp-pill-blue", "Human Confirmed"),
        "needs_review": ("qp-pill-amber", "Needs Review"),
        "unmatched": ("qp-pill-slate", "Unmatched"),
        "rejected": ("qp-pill-slate", "Rejected"),
    }

    for item in items:
        pill_cls, pill_text = status_pill_map.get(item["match_status"], ("qp-pill-slate", item["match_status"]))
        conf_val = item.get("match_confidence")
        conf_str = f"{conf_val:.1f}%" if conf_val is not None else "—"
        corrected_tag = ' <span class="qp-pill qp-pill-blue">Edited</span>' if item.get("human_corrected") else ""

        with st.container(border=True):
            st.markdown(
                (
                    '<div style="display:flex; justify-content:space-between; align-items:center; flex-wrap:wrap; gap:8px; margin-bottom:0.45rem;">'
                    f'<div><strong>#{item["line_number"]} {html.escape(item["product_name"])}</strong></div>'
                    f'<div><span class="qp-pill {pill_cls}">{html.escape(pill_text)} ({conf_str})</span>{corrected_tag}</div>'
                    '</div>'
                ),
                unsafe_allow_html=True,
            )

            # Build candidate options prioritizing top alternatives first
            item_choices: Dict[str, Optional[int]] = {"— Unmatched (Select Manually) —": None}
            seen_ids = set()
            for alt in item.get("alternatives", []):
                label = (
                    f"[{alt['confidence']:.0f}%] {alt['sku']} — {alt['name']} "
                    f"({currency} {alt['unit_price']:,.2f} / {alt['unit']}, {alt['availability_status']})"
                )
                item_choices[label] = alt["product_id"]
                seen_ids.add(alt["product_id"])

            for p in catalog_products:
                if p["id"] not in seen_ids:
                    label = f"[Catalog] {p['sku']} — {p['name']} ({currency} {p['unit_price']:,.2f} / {p['unit']})"
                    item_choices[label] = p["id"]

            option_labels = list(item_choices.keys())
            current_pid = item.get("matched_product_id")
            default_idx = 0
            if current_pid is not None:
                for idx_opt, lbl in enumerate(option_labels):
                    if item_choices[lbl] == current_pid:
                        default_idx = idx_opt
                        break

            with st.form(f"review_item_form_{item['id']}"):
                r1, r2, r3 = st.columns([2.6, 0.8, 0.8])
                chosen_match_label = r1.selectbox(
                    "Matched Catalog Product",
                    options=option_labels,
                    index=default_idx,
                    key=f"sel_prod_{item['id']}",
                )
                new_qty = r2.number_input(
                    "Qty",
                    min_value=0.001,
                    value=float(item["quantity"]),
                    step=1.0,
                    key=f"qty_{item['id']}",
                )
                new_unit = r3.text_input(
                    "Unit",
                    value=item.get("unit") or "Nos",
                    key=f"unit_{item['id']}",
                )
                save_item = st.form_submit_button("Confirm Match & Save", type="primary")

            if save_item:
                chosen_pid = item_choices[chosen_match_label]
                new_status = "confirmed" if chosen_pid is not None else "unmatched"
                try:
                    client.update_extracted_item(
                        token,
                        selected_inq["id"],
                        item["id"],
                        {
                            "quantity": new_qty,
                            "unit": new_unit.strip() or "Nos",
                            "matched_product_id": chosen_pid,
                            "match_status": new_status,
                        },
                    )
                    st.success(f"Saved item #{item['line_number']}.")
                    st.rerun()
                except APIError as exc:
                    st.error(exc.message)


# ---------------------------------------------------------------------------
# Page 4: Pricing & Quote Builder (Phase 5)
# ---------------------------------------------------------------------------

def render_pricing_page(token: str, company: Dict[str, Any]) -> None:
    currency = company.get("default_currency", "INR")
    st.markdown(
        (
            '<div style="margin-bottom:0.5rem;">'
            '<h1 class="qp-page-title">Deterministic Pricing &amp; Quote Builder</h1>'
            '<div class="qp-page-subtitle">'
            'Convert matched inquiries into draft quotations. All calculations use exact Python Decimal math and catalog prices.'
            '</div>'
            '</div>'
        ),
        unsafe_allow_html=True,
    )

    tab_create, tab_inspect = st.tabs(["💰 Generate Quote from Inquiry", "🧮 Inspect & Recalculate Quotation"])

    with tab_create:
        try:
            inquiries = client.list_inquiries(token)
            customers = client.list_customers(token)
        except APIError as exc:
            st.error(exc.message)
            return

        if not inquiries:
            st.markdown(
                _empty_state(
                    "No inquiries available",
                    "Upload or load an inquiry and run AI Extraction & Matching first.",
                    icon="💰",
                ),
                unsafe_allow_html=True,
            )
        else:
            inq_opts = {
                f"{i['inquiry_number']} — {i.get('customer_name') or 'Unassigned'} [{i['status']}]": i
                for i in inquiries
            }
            cust_opts: Dict[str, Optional[int]] = {"(Use inquiry customer)": None}
            for c in customers:
                cust_opts[c["name"]] = c["id"]

            with st.container(border=True):
                with st.form("create_quote_form"):
                    sel_inq_lbl = st.selectbox("Select Matched Inquiry *", options=list(inq_opts.keys()))
                    q1, q2, q3 = st.columns(3)
                    sel_cust_lbl = q1.selectbox("Override Customer (optional)", options=list(cust_opts.keys()))
                    disc_pct = q2.number_input("Quotation Discount (%)", min_value=0.0, max_value=100.0, value=0.0, step=0.5)
                    add_charges = q3.number_input(f"Additional Charges ({currency})", min_value=0.0, value=0.0, step=50.0)

                    q4, q5 = st.columns([1, 2])
                    val_days = q4.number_input("Validity (Days)", min_value=1, max_value=365, value=30)
                    notes = q5.text_input("Internal / Commercial Notes", placeholder="e.g. Freight included up to site gate")
                    terms = st.text_area(
                        "Terms & Conditions (optional — leave blank for company default)",
                        height=90,
                    )
                    gen_sub = st.form_submit_button("Generate Draft Quotation", type="primary", width="stretch")

                if gen_sub:
                    chosen_inq = inq_opts[sel_inq_lbl]
                    try:
                        created_q = client.create_quotation_from_inquiry(
                            token,
                            chosen_inq["id"],
                            {
                                "customer_id": cust_opts[sel_cust_lbl],
                                "discount_percent": disc_pct,
                                "additional_charges": add_charges,
                                "validity_days": int(val_days),
                                "terms_and_conditions": terms.strip() or None,
                                "notes": notes.strip() or None,
                            },
                        )
                        st.success(
                            f"Created Draft Quotation {created_q['quotation_number']} — "
                            f"Grand Total: {_format_currency(created_q['grand_total'], currency)}"
                        )
                    except APIError as exc:
                        st.error(exc.message)

    with tab_inspect:
        try:
            quotations = client.list_quotations(token)
        except APIError as exc:
            st.error(exc.message)
            return

        if not quotations:
            st.markdown(
                _empty_state(
                    "No quotations created yet",
                    "Generate a draft quotation from a matched inquiry in the first tab.",
                    icon="🧮",
                ),
                unsafe_allow_html=True,
            )
            return

        q_map = {
            f"{q['quotation_number']} — {q.get('customer_name') or 'Unassigned'} ({_format_currency(q['grand_total'], q['currency'])}) [{q['status']}]": q
            for q in quotations
        }
        chosen_q_lbl = st.selectbox("Select Quotation", options=list(q_map.keys()))
        q = q_map[chosen_q_lbl]

        # Totals KPI strip
        k1, k2, k3, k4 = st.columns(4)
        k1.markdown(_kpi_card("Subtotal", _format_currency(q["subtotal"], q["currency"]), f"Discount: {_format_currency(q['discount_amount'], q['currency'])}", "qp-accent-navy", "🧾", "qp-icon-navy"), unsafe_allow_html=True)
        k2.markdown(_kpi_card("Taxable Amount", _format_currency(q["taxable_amount"], q["currency"]), "After discounts", "qp-accent-blue", "📊", "qp-icon-blue"), unsafe_allow_html=True)
        k3.markdown(_kpi_card("Total GST", _format_currency(q["gst_amount"], q["currency"]), f"Additional: {_format_currency(q['additional_charges'], q['currency'])}", "qp-accent-amber", "🏛️", "qp-icon-amber"), unsafe_allow_html=True)
        k4.markdown(_kpi_card("Grand Total", _format_currency(q["grand_total"], q["currency"]), f"Status: {q['status'].replace('_', ' ').title()}", "qp-accent-emerald", "✓", "qp-icon-emerald"), unsafe_allow_html=True)

        st.markdown("<div style='height: 0.75rem;'></div>", unsafe_allow_html=True)

        pdf_col1, pdf_col2 = st.columns(2)
        with pdf_col1:
            if st.button("📄 Generate / Refresh PDF", type="primary", width="stretch"):
                try:
                    client.generate_quotation_pdf(token, q["id"])
                    st.success(f"PDF generated for {q['quotation_number']}!")
                    st.rerun()
                except APIError as exc:
                    st.error(exc.message)
        with pdf_col2:
            try:
                pdf_bytes = client.download_quotation_pdf(token, q["id"])
                st.download_button(
                    "⬇ Download Quotation PDF",
                    data=pdf_bytes,
                    file_name=f"{q['quotation_number']}_v{q['version']}.pdf",
                    mime="application/pdf",
                    width="stretch",
                )
            except APIError as exc:
                st.error(exc.message)

        with st.container(border=True):
            st.markdown(
                f'<div class="qp-card-title">Item-Wise Pricing Breakdown ({len(q["items"])} items)</div>'
                f'<div class="qp-card-sub">Valid until: {q.get("valid_until") or "—"} • Version {q["version"]}</div>',
                unsafe_allow_html=True,
            )
            df_items = pd.DataFrame(
                [
                    {
                        "#": it["line_number"],
                        "SKU": it.get("sku") or "—",
                        "Product": it["product_name"],
                        "Qty": it["quantity"],
                        "Unit": it["unit"],
                        "Unit Price": round(it["unit_price"], 2),
                        "Disc %": round(it["discount_percent"], 2),
                        "Taxable": round(it["taxable_amount"], 2),
                        "GST %": round(it["gst_rate"], 2),
                        "GST Amt": round(it["gst_amount"], 2),
                        "Line Total": round(it["line_total"], 2),
                    }
                    for it in q["items"]
                ]
            )
            st.dataframe(df_items, width="stretch", hide_index=True)

        if q["status"] != "approved":
            with st.container(border=True):
                st.markdown(
                    '<div class="qp-card-title">Adjust Commercial Terms &amp; Recalculate</div>'
                    '<div class="qp-card-sub">Modify quotation discount, additional charges, or terms deterministically</div>',
                    unsafe_allow_html=True,
                )
                with st.form(f"recalc_form_{q['id']}"):
                    r1, r2, r3 = st.columns(3)
                    new_disc = r1.number_input("Quotation Discount (%)", min_value=0.0, max_value=100.0, value=float(q["discount_percent"]), step=0.5)
                    new_add = r2.number_input(f"Additional Charges ({q['currency']})", min_value=0.0, value=float(q["additional_charges"]), step=50.0)
                    new_val = r3.number_input("Reset Validity (Days from today)", min_value=1, max_value=365, value=30)
                    new_terms = st.text_area("Terms & Conditions", value=q.get("terms_and_conditions") or "", height=90)
                    recalc_btn = st.form_submit_button("Recalculate Totals", type="primary")

                if recalc_btn:
                    try:
                        client.recalculate_quotation(
                            token,
                            q["id"],
                            {
                                "discount_percent": new_disc,
                                "additional_charges": new_add,
                                "validity_days": int(new_val),
                                "terms_and_conditions": new_terms.strip() or None,
                            },
                        )
                        st.success("Quotation recalculated deterministically!")
                        st.rerun()
                    except APIError as exc:
                        st.error(exc.message)


# ---------------------------------------------------------------------------
# Page 5: Approval Center (Phase 7)
# ---------------------------------------------------------------------------

def render_approval_center_page(token: str) -> None:
    st.markdown(
        (
            '<div style="margin-bottom:0.5rem;">'
            '<h1 class="qp-page-title">Approval Center</h1>'
            '<div class="qp-page-subtitle">'
            'Human-in-the-loop review queue. Edit line quantities/discounts, inspect totals, and approve or reject. '
            'Quotations are never sent automatically.'
            '</div>'
            '</div>'
        ),
        unsafe_allow_html=True,
    )

    try:
        all_quotes = client.list_quotations(token)
    except APIError as exc:
        st.error(exc.message)
        return

    drafts = [q for q in all_quotes if q["status"] in {"draft", "revised"}]
    pending = [q for q in all_quotes if q["status"] == "pending_approval"]

    # Section 1: Submit Drafts / Revisions for Approval
    if drafts:
        with st.container(border=True):
            st.markdown(
                f'<div class="qp-card-title">Ready to Submit for Approval ({len(drafts)})</div>'
                '<div class="qp-card-sub">Move draft or revised quotations into the pending review queue</div>',
                unsafe_allow_html=True,
            )
            draft_map = {
                f"{q['quotation_number']} (v{q['version']}) — {q.get('customer_name') or 'Unassigned'} | {_format_currency(q['grand_total'], q['currency'])}": q
                for q in drafts
            }
            s1, s2 = st.columns([3.0, 1.2], vertical_alignment="bottom")
            sel_draft = s1.selectbox("Select Draft Quotation", options=list(draft_map.keys()))
            if s2.button("Submit for Approval", type="primary", width="stretch"):
                try:
                    client.submit_for_approval(token, draft_map[sel_draft]["id"])
                    st.success("Submitted to Approval Queue!")
                    st.rerun()
                except APIError as exc:
                    st.error(exc.message)

    st.markdown("<div style='height: 0.5rem;'></div>", unsafe_allow_html=True)

    # Section 2: Pending Approval Queue
    with st.container(border=True):
        st.markdown(
            f'<div class="qp-card-title">Pending Approval Queue ({len(pending)})</div>'
            '<div class="qp-card-sub">Review line items, make final adjustments, and record approval decision</div>',
            unsafe_allow_html=True,
        )
        if not pending:
            st.markdown(
                _empty_state(
                    "No quotations pending approval",
                    "Submit a draft quotation above or create one in 'Pricing & Quote Builder'.",
                    icon="✅",
                ),
                unsafe_allow_html=True,
            )
            return

        pending_map = {
            f"{q['quotation_number']} (v{q['version']}) — {q.get('customer_name') or 'Unassigned'} | {_format_currency(q['grand_total'], q['currency'])}": q
            for q in pending
        }
        chosen_lbl = st.selectbox("Select Pending Quotation to Review", options=list(pending_map.keys()))
        q = pending_map[chosen_lbl]

        # Line-item inline editor
        st.markdown("**Line Items (Editable before Approval):**")
        edited_lines = []
        for it in q["items"]:
            lc1, lc2, lc3, lc4 = st.columns([2.5, 0.8, 0.8, 1.0])
            lc1.markdown(f"**#{it['line_number']} {html.escape(it['product_name'])}** (`{it.get('sku') or '—'}`)")
            qty_val = lc2.number_input(
                "Qty",
                min_value=0.001,
                value=float(it["quantity"]),
                step=1.0,
                key=f"app_qty_{q['id']}_{it['id']}",
            )
            disc_val = lc3.number_input(
                "Disc %",
                min_value=0.0,
                max_value=100.0,
                value=float(it["discount_percent"]),
                step=0.5,
                key=f"app_disc_{q['id']}_{it['id']}",
            )
            lc4.metric("Line Total", _format_currency(it["line_total"], q["currency"]))
            edited_lines.append({"id": it["id"], "quantity": qty_val, "discount_percent": disc_val})

        if st.button("Save Line Edits & Recalculate", key=f"save_lines_{q['id']}"):
            try:
                client.recalculate_quotation(
                    token,
                    q["id"],
                    {
                        "discount_percent": float(q["discount_percent"]),
                        "additional_charges": float(q["additional_charges"]),
                        "items": edited_lines,
                    },
                )
                st.success("Line items recalculated deterministically!")
                st.rerun()
            except APIError as exc:
                st.error(exc.message)

        st.markdown(
            f"**Subtotal:** {_format_currency(q['subtotal'], q['currency'])} | "
            f"**Taxable:** {_format_currency(q['taxable_amount'], q['currency'])} | "
            f"**GST:** {_format_currency(q['gst_amount'], q['currency'])} | "
            f"**Grand Total:** {_format_currency(q['grand_total'], q['currency'])}"
        )

        st.markdown("<hr />", unsafe_allow_html=True)
        comments = st.text_area("Reviewer Comments", placeholder="Optional approval notes or rejection reason", key=f"rev_cmt_{q['id']}")

        b1, b2, b3 = st.columns(3)
        if b1.button("✅ Approve Quotation", type="primary", width="stretch", key=f"app_btn_{q['id']}"):
            try:
                client.review_quotation(token, q["id"], "approved", comments.strip() or None)
                st.success(f"Quotation {q['quotation_number']} APPROVED! (Not sent automatically.)")
                st.rerun()
            except APIError as exc:
                st.error(exc.message)
        if b2.button("↩ Request Changes", width="stretch", key=f"chg_btn_{q['id']}"):
            try:
                client.review_quotation(token, q["id"], "requested_changes", comments.strip() or None)
                st.info(f"Returned {q['quotation_number']} to Draft for edits.")
                st.rerun()
            except APIError as exc:
                st.error(exc.message)
        if b3.button("❌ Reject Quotation", width="stretch", key=f"rej_btn_{q['id']}"):
            try:
                client.review_quotation(token, q["id"], "rejected", comments.strip() or None)
                st.warning(f"Quotation {q['quotation_number']} rejected.")
                st.rerun()
            except APIError as exc:
                st.error(exc.message)


# ---------------------------------------------------------------------------
# Page 6: Quotation History (Phase 7)
# ---------------------------------------------------------------------------

def render_history_page(token: str) -> None:
    st.markdown(
        (
            '<div style="margin-bottom:0.5rem;">'
            '<h1 class="qp-page-title">Quotation History</h1>'
            '<div class="qp-page-subtitle">'
            'Search, filter by date and status, download PDFs, inspect approval logs, and create revisions.'
            '</div>'
            '</div>'
        ),
        unsafe_allow_html=True,
    )

    f1, f2, f3, f4 = st.columns([2.0, 1.2, 1.0, 1.0])
    search_q = f1.text_input("Search Quote # or Customer", placeholder="QT-2026... or Meghdoot")
    status_f = f2.selectbox(
        "Status",
        options=["All", "draft", "pending_approval", "approved", "rejected", "revised"],
    )
    use_dates = f3.checkbox("Filter by date", value=False)
    start_d = None
    end_d = None
    if use_dates:
        start_val = f3.date_input("From")
        end_val = f4.date_input("To")
        start_d = start_val.isoformat()
        end_d = end_val.isoformat()

    try:
        quotes = client.list_quotations(
            token,
            status_filter=status_f,
            search=search_q,
            start_date=start_d,
            end_date=end_d,
        )
    except APIError as exc:
        st.error(exc.message)
        return

    with st.container(border=True):
        st.markdown(
            f'<div class="qp-card-title">Quotation Records ({len(quotes)})</div>'
            '<div class="qp-card-sub">Full commercial &amp; approval audit history</div>',
            unsafe_allow_html=True,
        )
        if not quotes:
            st.markdown(
                _empty_state("No matching quotations found", "Adjust your filters or generate a quotation first.", icon="📚"),
                unsafe_allow_html=True,
            )
            return

        df_hist = pd.DataFrame(
            [
                {
                    "Quotation #": q["quotation_number"],
                    "Ver": f"v{q['version']}",
                    "Customer": q.get("customer_name") or "—",
                    "Status": q["status"].replace("_", " ").title(),
                    "Grand Total": _format_currency(q["grand_total"], q["currency"]),
                    "Valid Until": q.get("valid_until") or "—",
                    "Created": _format_timestamp(q["created_at"]),
                }
                for q in quotes
            ]
        )
        st.dataframe(df_hist, width="stretch", hide_index=True)

        q_opts = {
            f"{q['quotation_number']} (v{q['version']}) — {q['status'].upper()} | {_format_currency(q['grand_total'], q['currency'])}": q
            for q in quotes
        }
        chosen_lbl = st.selectbox("Inspect Quotation Details", options=list(q_opts.keys()))
        sel_q = q_opts[chosen_lbl]

        a1, a2 = st.columns(2)
        with a1:
            try:
                pdf_bytes = client.download_quotation_pdf(token, sel_q["id"])
                st.download_button(
                    "⬇ Download PDF",
                    data=pdf_bytes,
                    file_name=f"{sel_q['quotation_number']}_v{sel_q['version']}.pdf",
                    mime="application/pdf",
                    width="stretch",
                )
            except APIError as exc:
                st.error(exc.message)
        with a2:
            if st.button("🔄 Create New Revision (v+1)", width="stretch"):
                try:
                    rev = client.revise_quotation(token, sel_q["id"])
                    st.success(f"Created revision v{rev['version']} (status: revised). Edit it in Pricing & Quote Builder.")
                    st.rerun()
                except APIError as exc:
                    st.error(exc.message)

        approvals = sel_q.get("approval_records", [])
        if approvals:
            st.markdown("**Approval History:**")
            for rec in approvals:
                st.markdown(
                    f"- **{rec['decision'].replace('_', ' ').title()}** by "
                    f"{rec.get('reviewer_name') or 'Reviewer'} on {_format_timestamp(rec['decided_at'])}"
                    + (f" — _{rec['comments']}_" if rec.get("comments") else "")
                )


# ---------------------------------------------------------------------------
# Page 7: Product Catalog (Phase 2)
# ---------------------------------------------------------------------------

def render_catalog_page(token: str, company: Dict[str, Any]) -> None:
    currency = company.get("default_currency", "INR")
    head_left, head_right = st.columns([2.8, 1.7], vertical_alignment="center")
    with head_left:
        st.markdown(
            (
                '<div style="margin-bottom:0.25rem;">'
                '<h1 class="qp-page-title">Product Catalog</h1>'
                '<div class="qp-page-subtitle">'
                'Authoritative SKU prices, GST rates, and stock availability (never invented by AI).'
                '</div>'
                '</div>'
            ),
            unsafe_allow_html=True,
        )
    with head_right:
        btn_demo, btn_csv = st.columns(2)
        with btn_demo:
            if st.button("⚡ Load Demo Data", type="primary", width="stretch"):
                try:
                    res = client.load_demo_data(token)
                    st.success(res["message"])
                    st.rerun()
                except APIError as exc:
                    st.error(exc.message)
        with btn_csv:
            try:
                csv_bytes = client.export_products_csv(token)
                st.download_button(
                    "⬇ Export CSV",
                    data=csv_bytes,
                    file_name="quotepilot_catalog.csv",
                    mime="text/csv",
                    width="stretch",
                )
            except APIError as exc:
                st.error(exc.message)

    # Filter bar
    try:
        categories = ["All"] + client.list_categories(token)
    except APIError:
        categories = ["All"]

    f1, f2, f3 = st.columns([2.2, 1.2, 1.1])
    with f1:
        search_q = st.text_input("Search SKU, name, or specs", placeholder="e.g. MCB, XLPE, 16A, High Bay")
    with f2:
        selected_cat = st.selectbox("Category", options=categories)
    with f3:
        selected_avail = st.selectbox(
            "Availability",
            options=["All", "in_stock", "low_stock", "made_to_order", "out_of_stock"],
        )

    try:
        products = client.list_products(
            token,
            search=search_q,
            category=selected_cat,
            availability_status=selected_avail,
        )
    except APIError as exc:
        st.error(exc.message)
        return

    with st.container(border=True):
        st.markdown(
            f'<div class="qp-card-title">Catalog Items ({len(products)})</div>'
            '<div class="qp-card-sub">Live products stored in SQLAlchemy database</div>',
            unsafe_allow_html=True,
        )
        if not products:
            st.markdown(
                _empty_state(
                    "No products in catalog yet",
                    "Click 'Load Demo Data' above to populate 30 fictional electrical & MEP products, "
                    "or add your own products / import a CSV below.",
                    icon="📦",
                ),
                unsafe_allow_html=True,
            )
        else:
            df = pd.DataFrame(
                [
                    {
                        "SKU": p["sku"],
                        "Product Name": p["name"],
                        "Category": p["category"],
                        "Unit": p["unit"],
                        f"Unit Price ({currency})": round(float(p["unit_price"]), 2),
                        "GST %": round(float(p["gst_rate"]), 2),
                        "Availability": p["availability_status"].replace("_", " ").title(),
                        "Lead (Days)": p["lead_time_days"] if p["lead_time_days"] is not None else "—",
                        "Demo": "Fictional" if p["is_demo"] else "Custom",
                    }
                    for p in products
                ]
            )
            st.dataframe(df, width="stretch", hide_index=True, height=360)

    st.markdown("<div style='height: 0.75rem;'></div>", unsafe_allow_html=True)

    tab_add, tab_edit, tab_import = st.tabs(["➕ Add Product", "✏️ Edit / Delete Product", "📤 Import CSV"])

    with tab_add:
        with st.container(border=True):
            with st.form("add_product_form", clear_on_submit=True):
                c1, c2, c3 = st.columns(3)
                sku = c1.text_input("SKU *", placeholder="SWG-MCB-20SP")
                name = c2.text_input("Product Name *", placeholder="20A Single Pole MCB (C-Curve)")
                category = c3.text_input("Category *", placeholder="Switchgear & Protection")

                c4, c5, c6, c7 = st.columns(4)
                unit = c4.text_input("Unit *", value="Nos")
                unit_price = c5.number_input("Unit Price *", min_value=0.0, value=210.0, step=10.0)
                gst_rate = c6.number_input("GST Rate (%) *", min_value=0.0, max_value=100.0, value=18.0, step=1.0)
                avail = c7.selectbox(
                    "Availability",
                    options=["in_stock", "low_stock", "made_to_order", "out_of_stock"],
                )

                c8, c9 = st.columns([3, 1])
                specs = c8.text_input("Technical Specifications", placeholder="20A, 1P, 240V AC, 10kA breaking capacity")
                lead_days = c9.number_input("Lead Time (Days)", min_value=0, max_value=365, value=3, step=1)

                add_submitted = st.form_submit_button("Add Product", type="primary", width="stretch")

            if add_submitted:
                if not sku.strip() or not name.strip() or not category.strip():
                    st.error("SKU, Product Name, and Category are required.")
                else:
                    try:
                        client.create_product(
                            token,
                            {
                                "sku": sku.strip(),
                                "name": name.strip(),
                                "category": category.strip(),
                                "specifications": specs.strip() or None,
                                "unit": unit.strip() or "Nos",
                                "unit_price": unit_price,
                                "gst_rate": gst_rate,
                                "availability_status": avail,
                                "lead_time_days": int(lead_days),
                            },
                        )
                        st.success(f"Added product {sku.strip().upper()}!")
                        st.rerun()
                    except APIError as exc:
                        st.error(exc.message)

    with tab_edit:
        with st.container(border=True):
            if not products:
                st.info("Add or load products first to edit or delete them.")
            else:
                product_options = {f"{p['sku']} — {p['name']}": p for p in products}
                selected_label = st.selectbox("Select product to modify", options=list(product_options.keys()))
                sel = product_options[selected_label]

                with st.form("edit_product_form"):
                    ec1, ec2, ec3 = st.columns(3)
                    e_sku = ec1.text_input("SKU", value=sel["sku"])
                    e_name = ec2.text_input("Product Name", value=sel["name"])
                    e_cat = ec3.text_input("Category", value=sel["category"])

                    ec4, ec5, ec6, ec7 = st.columns(4)
                    e_unit = ec4.text_input("Unit", value=sel["unit"])
                    e_price = ec5.number_input("Unit Price", min_value=0.0, value=float(sel["unit_price"]), step=10.0)
                    e_gst = ec6.number_input("GST Rate (%)", min_value=0.0, max_value=100.0, value=float(sel["gst_rate"]), step=1.0)
                    avail_opts = ["in_stock", "low_stock", "made_to_order", "out_of_stock"]
                    avail_idx = avail_opts.index(sel["availability_status"]) if sel["availability_status"] in avail_opts else 0
                    e_avail = ec7.selectbox("Availability", options=avail_opts, index=avail_idx)

                    ec8, ec9 = st.columns([3, 1])
                    e_specs = ec8.text_input("Technical Specifications", value=sel.get("specifications") or "")
                    e_lead = ec9.number_input("Lead Time (Days)", min_value=0, max_value=365, value=int(sel.get("lead_time_days") or 3))

                    save_col, del_col = st.columns(2)
                    save_btn = save_col.form_submit_button("Save Changes", type="primary", width="stretch")
                    del_btn = del_col.form_submit_button("Delete Product", width="stretch")

                if save_btn:
                    try:
                        client.update_product(
                            token,
                            sel["id"],
                            {
                                "sku": e_sku.strip(),
                                "name": e_name.strip(),
                                "category": e_cat.strip(),
                                "specifications": e_specs.strip() or None,
                                "unit": e_unit.strip(),
                                "unit_price": e_price,
                                "gst_rate": e_gst,
                                "availability_status": e_avail,
                                "lead_time_days": int(e_lead),
                            },
                        )
                        st.success("Product updated.")
                        st.rerun()
                    except APIError as exc:
                        st.error(exc.message)

                if del_btn:
                    try:
                        client.delete_product(token, sel["id"])
                        st.success(f"Deleted {sel['sku']}.")
                        st.rerun()
                    except APIError as exc:
                        st.error(exc.message)

    with tab_import:
        with st.container(border=True):
            st.caption(
                "Required CSV columns: `sku`, `name`, `category`, `unit_price`. "
                "Optional: `specifications`, `unit`, `gst_rate`, `availability_status`, `lead_time_days`."
            )
            uploaded_csv = st.file_uploader("Upload catalog CSV", type=["csv"])
            update_existing = st.checkbox("Update existing products when SKU matches", value=True)
            if uploaded_csv is not None:
                if st.button("Import CSV Now", type="primary"):
                    try:
                        res = client.import_products_csv(
                            token,
                            uploaded_csv.name,
                            uploaded_csv.getvalue(),
                            update_existing=update_existing,
                        )
                        st.success(
                            f"Import complete — Created: {res['created']}, "
                            f"Updated: {res['updated']}, Skipped: {res['skipped']}"
                        )
                        if res.get("errors"):
                            with st.expander("View skipped row details"):
                                for err in res["errors"]:
                                    st.write(f"- {err}")
                    except APIError as exc:
                        st.error(exc.message)


# ---------------------------------------------------------------------------
# Page 3: Customers (Phase 2)
# ---------------------------------------------------------------------------

def render_customers_page(token: str) -> None:
    st.markdown(
        (
            '<div style="margin-bottom:0.5rem;">'
            '<h1 class="qp-page-title">Customer Profiles</h1>'
            '<div class="qp-page-subtitle">'
            'B2B contractors, industrial buyers, and MEP clients receiving quotations.'
            '</div>'
            '</div>'
        ),
        unsafe_allow_html=True,
    )

    try:
        customers = client.list_customers(token)
    except APIError as exc:
        st.error(exc.message)
        return

    with st.container(border=True):
        st.markdown(
            f'<div class="qp-card-title">Registered Customers ({len(customers)})</div>'
            '<div class="qp-card-sub">Fictional demo customers are clearly tagged</div>',
            unsafe_allow_html=True,
        )
        if not customers:
            st.markdown(
                _empty_state(
                    "No customers added yet",
                    "Add a customer below or load the fictional demo dataset from the Product Catalog page.",
                    icon="🏢",
                ),
                unsafe_allow_html=True,
            )
        else:
            df = pd.DataFrame(
                [
                    {
                        "Customer Name": c["name"],
                        "Contact Person": c.get("contact_person") or "—",
                        "Email": c.get("email") or "—",
                        "Phone": c.get("phone") or "—",
                        "GSTIN": c.get("gstin") or "—",
                        "Type": "Fictional Demo" if c["is_demo"] else "Custom",
                    }
                    for c in customers
                ]
            )
            st.dataframe(df, width="stretch", hide_index=True)

    st.markdown("<div style='height: 0.75rem;'></div>", unsafe_allow_html=True)

    with st.container(border=True):
        st.markdown(
            '<div class="qp-card-title">Add New Customer</div>'
            '<div class="qp-card-sub">Create a B2B customer profile for future quotations</div>',
            unsafe_allow_html=True,
        )
        with st.form("add_customer_form", clear_on_submit=True):
            c1, c2, c3 = st.columns(3)
            c_name = c1.text_input("Company / Customer Name *", placeholder="Shakti MEP Contractors Pvt. Ltd.")
            c_contact = c2.text_input("Contact Person", placeholder="Suresh Menon")
            c_email = c3.text_input("Email", placeholder="purchase@shaktimep.com")

            c4, c5, c6 = st.columns(3)
            c_phone = c4.text_input("Phone", placeholder="+91-98765-43210")
            c_gstin = c5.text_input("GSTIN", placeholder="27AABCS1234F1Z5")
            c_bill = c6.text_input("Billing Address", placeholder="Andheri East, Mumbai")

            c_ship = st.text_input("Shipping / Site Address", placeholder="Same as billing or project site address")
            c_submit = st.form_submit_button("Add Customer", type="primary", width="stretch")

        if c_submit:
            if not c_name.strip():
                st.error("Customer Name is required.")
            else:
                try:
                    client.create_customer(
                        token,
                        {
                            "name": c_name.strip(),
                            "contact_person": c_contact.strip() or None,
                            "email": c_email.strip() or None,
                            "phone": c_phone.strip() or None,
                            "gstin": c_gstin.strip() or None,
                            "billing_address": c_bill.strip() or None,
                            "shipping_address": c_ship.strip() or None,
                        },
                    )
                    st.success(f"Customer '{c_name.strip()}' added!")
                    st.rerun()
                except APIError as exc:
                    st.error(exc.message)


# ---------------------------------------------------------------------------
# Page 4: System Status & Roadmap
# ---------------------------------------------------------------------------

def render_roadmap_page(health: Optional[Dict[str, Any]]) -> None:
    st.markdown(
        """
        <div class="qp-page-header">
            <div>
                <h1 class="qp-page-title">System Status &amp; Roadmap</h1>
                <div class="qp-page-subtitle">
                    Live backend diagnostics and honest implementation progress across Phases 1–8.
                </div>
            </div>
        </div>
        """,
        unsafe_allow_html=True,
    )

    if health:
        col1, col2, col3, col4 = st.columns(4)
        with col1:
            st.markdown(_kpi_card("API Status", health["status"].upper(), f"Version {health['version']}", "qp-accent-emerald"), unsafe_allow_html=True)
        with col2:
            db_state = "Connected" if health["database_connected"] else "Error"
            st.markdown(_kpi_card("Database", db_state, f"Dialect: {health['database_dialect']}", "qp-accent-blue"), unsafe_allow_html=True)
        with col3:
            st.markdown(_kpi_card("Environment", health["environment"].title(), "Loaded from env variables", "qp-accent-navy"), unsafe_allow_html=True)
        with col4:
            llm_state = "Configured" if health["llm_configured"] else "Demo Mode"
            st.markdown(_kpi_card("AI Extraction Mode", llm_state, "API keys never leave backend", "qp-accent-amber"), unsafe_allow_html=True)

    st.markdown("<div style='height: 1.25rem;'></div>", unsafe_allow_html=True)
    st.markdown("### Implementation Phases")
    st.caption(
        "To keep the codebase modular and free of fake or nonfunctional buttons, upcoming modules "
        "will appear in the sidebar as each phase is implemented and tested."
    )

    try:
        roadmap = client.get_roadmap()
        badge_map = {
            "completed": ("qp-pill-green", "Completed"),
            "next": ("qp-pill-blue", "Next Up"),
            "planned": ("qp-pill-slate", "Planned"),
        }
        for phase in roadmap.get("phases", []):
            pill_cls, pill_text = badge_map.get(phase["status"], ("qp-pill-slate", phase["status"]))
            st.markdown(
                f"""
                <div class="qp-roadmap-row">
                    <div>
                        <div class="qp-roadmap-phase">Phase {phase['phase']}</div>
                        <div class="qp-roadmap-title">{html.escape(phase['title'])}</div>
                        <div class="qp-roadmap-desc">{html.escape(phase['description'])}</div>
                    </div>
                    <div>
                        <span class="qp-pill {pill_cls}">{html.escape(pill_text)}</span>
                    </div>
                </div>
                """,
                unsafe_allow_html=True,
            )
    except APIError as exc:
        st.error(f"Could not load roadmap from backend: {exc.message}")


# ---------------------------------------------------------------------------
# Page 3: Workspace Settings (Read-only in Phase 1)
# ---------------------------------------------------------------------------

def render_settings_page(user: Dict[str, Any], company: Dict[str, Any], health: Optional[Dict[str, Any]]) -> None:
    st.markdown(
        """
        <div class="qp-page-header">
            <div>
                <h1 class="qp-page-title">Workspace Settings</h1>
                <div class="qp-page-subtitle">
                    Company profile, user session details, and non-secret system configuration (read-only in Phase 1).
                </div>
            </div>
        </div>
        """,
        unsafe_allow_html=True,
    )

    left, right = st.columns(2)
    with left:
        with st.container(border=True):
            st.markdown(
                '<div class="qp-card-title">Company Profile</div>'
                '<div class="qp-card-sub">Used on quotation PDF headers starting in Phase 6</div>',
                unsafe_allow_html=True,
            )
            info = {
                "Company Name": company.get("name"),
                "Workspace Type": "Fictional Demo Data" if company.get("is_demo") else "Standard Workspace",
                "Address": company.get("address") or "Not set",
                "City / State": f"{company.get('city') or '—'}, {company.get('state') or '—'}",
                "Country": company.get("country"),
                "GSTIN": company.get("gstin") or "Not set",
                "Default Currency": company.get("default_currency"),
                "Default Validity (Days)": str(company.get("default_validity_days", 30)),
                "Default Payment Terms": company.get("default_payment_terms") or "Not set",
            }
            st.dataframe(
                pd.DataFrame([{"Field": k, "Value": v} for k, v in info.items()]),
                width="stretch",
                hide_index=True,
            )

    with right:
        with st.container(border=True):
            st.markdown(
                '<div class="qp-card-title">Authenticated User &amp; Security Notice</div>'
                '<div class="qp-card-sub">Active session details fetched from /api/v1/auth/me</div>',
                unsafe_allow_html=True,
            )
            user_info = {
                "Full Name": user.get("full_name"),
                "Email": user.get("email"),
                "Role": user.get("role", "").title(),
                "Account Status": "Active" if user.get("is_active") else "Inactive",
                "AI Mode": health.get("ai_mode") if health else "Unknown",
                "Secrets Exposure": "API keys remain strictly backend-only",
            }
            st.dataframe(
                pd.DataFrame([{"Field": k, "Value": v} for k, v in user_info.items()]),
                width="stretch",
                hide_index=True,
            )
            st.info(
                "Editable company settings, logo upload, and configurable commercial terms "
                "will be added alongside Quotation PDF Generation."
            )


# ---------------------------------------------------------------------------
# Main App Orchestrator
# ---------------------------------------------------------------------------

def main() -> None:
    _init_session_state()
    health = _fetch_health_safe()

    token = st.session_state.get("auth_token")
    if not token:
        render_auth_page(health)
        return

    # Refresh profile on demand or ensure token is still valid
    try:
        profile = client.get_me(token)
        st.session_state["user"] = profile["user"]
        st.session_state["company"] = profile["company"]
    except APIError as exc:
        if exc.status_code == 401:
            st.warning("Your session has expired. Please sign in again.")
            _logout()
            return
        st.error(exc.message)
        return

    user = st.session_state["user"]
    company = st.session_state["company"]

    page = render_sidebar(user, company, health)

    if page == "Dashboard":
        try:
            with st.spinner("Loading live dashboard metrics..."):
                summary = client.get_dashboard_summary(token)
            render_dashboard_page(summary, company, health)
        except APIError as exc:
            st.error(f"Failed to load dashboard summary: {exc.message}")
    elif page == "Inquiries":
        render_inquiries_page(token)
    elif page == "AI Extraction & Matching":
        render_extraction_page(token, company, health)
    elif page == "Pricing & Quote Builder":
        render_pricing_page(token, company)
    elif page == "Approval Center":
        render_approval_center_page(token)
    elif page == "Quotation History":
        render_history_page(token)
    elif page == "Product Catalog":
        render_catalog_page(token, company)
    elif page == "Customers":
        render_customers_page(token)
    elif page == "System Status & Roadmap":
        render_roadmap_page(health)
    elif page == "Workspace Settings":
        render_settings_page(user, company, health)


if __name__ == "__main__":
    main()
