"""
Custom enterprise SaaS CSS for QuotePilot AI (Streamlit).

Palette:
- Navy Primary: #0F1F3D
- Navy Elevated: #162B4D
- Accent Blue: #2563EB
- Soft Blue Tint: #EFF6FF
- Canvas Background: #F4F7FB
- Card Surface: #FFFFFF
- Border: #E2E8F0
- Primary Text: #0F172A
- Muted Text: #64748B
"""

CUSTOM_CSS = """
<style>
@import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700&display=swap');

html, body, [class*="css"] {
    font-family: 'Inter', -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, sans-serif;
}

/* Main workspace background */
.stApp {
    background-color: #F4F7FB;
    color: #0F172A;
}

/* Reduce excessive default padding while keeping breathing room */
.block-container {
    padding-top: 2.75rem;
    padding-bottom: 2.5rem;
    max-width: 1280px;
}

/* Hide Streamlit footer and menu clutter */
#MainMenu { visibility: hidden; }
footer { visibility: hidden; }
header[data-testid="stHeader"] {
    background: rgba(244, 247, 251, 0.85);
    backdrop-filter: blur(8px);
}

/* Sidebar styling - Deep Enterprise Navy */
section[data-testid="stSidebar"] {
    background: linear-gradient(180deg, #0F1F3D 0%, #162B4D 100%);
    border-right: 1px solid #1E3A5F;
}
section[data-testid="stSidebar"] * {
    color: #E2E8F0;
}
section[data-testid="stSidebar"] .stRadio label {
    padding: 0.55rem 0.75rem;
    border-radius: 8px;
    transition: background-color 0.15s ease;
    font-weight: 500;
    font-size: 0.92rem;
}
section[data-testid="stSidebar"] .stRadio label:hover {
    background-color: rgba(255, 255, 255, 0.08);
}
section[data-testid="stSidebar"] hr {
    border-color: rgba(255, 255, 255, 0.12);
    margin: 0.9rem 0;
}

/* Brand block inside sidebar */
.qp-brand {
    display: flex;
    align-items: center;
    gap: 10px;
    padding: 0.35rem 0 0.75rem 0;
}
.qp-brand-icon {
    width: 38px;
    height: 38px;
    border-radius: 10px;
    background: linear-gradient(135deg, #3B82F6 0%, #2563EB 100%);
    display: flex;
    align-items: center;
    justify-content: center;
    font-weight: 700;
    font-size: 1rem;
    color: #FFFFFF !important;
    box-shadow: 0 4px 12px rgba(37, 99, 235, 0.35);
}
.qp-brand-title {
    font-size: 1.08rem;
    font-weight: 700;
    color: #FFFFFF !important;
    letter-spacing: -0.01em;
    line-height: 1.15;
}
.qp-brand-sub {
    font-size: 0.72rem;
    color: #93C5FD !important;
    font-weight: 500;
}

/* User card in sidebar */
.qp-user-card {
    background: rgba(255, 255, 255, 0.07);
    border: 1px solid rgba(255, 255, 255, 0.12);
    border-radius: 10px;
    padding: 0.75rem 0.85rem;
    margin-bottom: 0.75rem;
}
.qp-user-name {
    font-size: 0.88rem;
    font-weight: 600;
    color: #FFFFFF !important;
}
.qp-user-meta {
    font-size: 0.75rem;
    color: #CBD5E1 !important;
    margin-top: 2px;
}

/* Mode pill */
.qp-pill {
    display: inline-block;
    padding: 0.25rem 0.65rem;
    border-radius: 999px;
    font-size: 0.74rem;
    font-weight: 600;
    letter-spacing: 0.01em;
}
.qp-pill-blue {
    background: #EFF6FF;
    color: #1D4ED8;
    border: 1px solid #BFDBFE;
}
.qp-pill-amber {
    background: #FFFBEB;
    color: #B45309;
    border: 1px solid #FDE68A;
}
.qp-pill-green {
    background: #ECFDF5;
    color: #047857;
    border: 1px solid #A7F3D0;
}
.qp-pill-slate {
    background: #F1F5F9;
    color: #475569;
    border: 1px solid #CBD5E1;
}

/* Page header */
.qp-page-header {
    display: flex;
    justify-content: space-between;
    align-items: flex-start;
    flex-wrap: wrap;
    gap: 12px;
    margin-bottom: 1.25rem;
}
.qp-page-title {
    font-size: 1.65rem;
    font-weight: 700;
    color: #0F1F3D;
    letter-spacing: -0.02em;
    margin: 0;
    line-height: 1.2;
}
.qp-page-subtitle {
    font-size: 0.92rem;
    color: #64748B;
    margin-top: 4px;
}

/* KPI metric cards */
.qp-kpi-card {
    background: #FFFFFF;
    border: 1px solid #E2E8F0;
    border-radius: 14px;
    padding: 1.15rem 1.25rem;
    box-shadow: 0 1px 3px rgba(15, 31, 61, 0.04);
    height: 100%;
    transition: transform 0.16s ease, box-shadow 0.16s ease, border-color 0.16s ease;
}
.qp-kpi-card:hover {
    transform: translateY(-2px);
    border-color: #CBD5E1;
    box-shadow: 0 10px 24px rgba(15, 31, 61, 0.07);
}
.qp-kpi-top {
    display: flex;
    justify-content: space-between;
    align-items: center;
    margin-bottom: 0.55rem;
}
.qp-kpi-label {
    font-size: 0.74rem;
    font-weight: 700;
    text-transform: uppercase;
    letter-spacing: 0.05em;
    color: #64748B;
}
.qp-kpi-icon {
    width: 30px;
    height: 30px;
    border-radius: 8px;
    display: flex;
    align-items: center;
    justify-content: center;
    font-size: 0.88rem;
    font-weight: 700;
}
.qp-icon-navy { background: #EEF2FF; color: #1E3A8A; }
.qp-icon-blue { background: #EFF6FF; color: #2563EB; }
.qp-icon-amber { background: #FFFBEB; color: #D97706; }
.qp-icon-emerald { background: #ECFDF5; color: #059669; }
.qp-kpi-value {
    font-size: 1.85rem;
    font-weight: 700;
    color: #0F1F3D;
    letter-spacing: -0.025em;
    line-height: 1.15;
    font-variant-numeric: tabular-nums;
}
.qp-kpi-foot {
    font-size: 0.78rem;
    color: #64748B;
    margin-top: 0.45rem;
}
.qp-accent-navy { border-top: 3px solid #0F1F3D; }
.qp-accent-blue { border-top: 3px solid #2563EB; }
.qp-accent-amber { border-top: 3px solid #D97706; }
.qp-accent-emerald { border-top: 3px solid #059669; }

/* Standard white panel card (native Streamlit bordered containers) */
div[data-testid="stVerticalBlockBorderWrapper"] {
    background: #FFFFFF;
    border: 1px solid #E2E8F0 !important;
    border-radius: 12px !important;
    padding: 0.35rem 0.45rem !important;
    box-shadow: 0 1px 2px rgba(15, 31, 61, 0.04);
}
.qp-card-title {
    font-size: 0.98rem;
    font-weight: 600;
    color: #0F1F3D;
    margin-bottom: 0.15rem;
}
.qp-card-sub {
    font-size: 0.82rem;
    color: #64748B;
    margin-bottom: 0.65rem;
}

/* Empty state box */
.qp-empty {
    background: linear-gradient(180deg, #F8FAFC 0%, #F1F5F9 100%);
    border: 1px dashed #CBD5E1;
    border-radius: 12px;
    padding: 1.85rem 1.25rem;
    text-align: center;
    color: #475569;
}
.qp-empty-badge {
    width: 38px;
    height: 38px;
    border-radius: 50%;
    background: #EFF6FF;
    color: #2563EB;
    display: inline-flex;
    align-items: center;
    justify-content: center;
    font-size: 1rem;
    font-weight: 700;
    margin-bottom: 0.6rem;
    border: 1px solid #BFDBFE;
}
.qp-empty-title {
    font-size: 0.95rem;
    font-weight: 600;
    color: #0F1F3D;
    margin-bottom: 0.35rem;
}
.qp-empty-desc {
    font-size: 0.82rem;
    color: #64748B;
    max-width: 420px;
    margin: 0 auto;
    line-height: 1.5;
}

/* Login hero card */
.qp-login-hero {
    background: linear-gradient(145deg, #0F1F3D 0%, #1D3A6B 100%);
    color: #FFFFFF;
    border-radius: 14px;
    padding: 2rem 2rem;
    height: 100%;
    box-shadow: 0 12px 28px rgba(15, 31, 61, 0.14);
}
.qp-login-hero h2 {
    color: #FFFFFF;
    font-size: 1.55rem;
    font-weight: 700;
    margin: 0.9rem 0 0.5rem 0;
    line-height: 1.25;
}
.qp-login-hero p {
    color: #CBD5E1;
    font-size: 0.9rem;
    line-height: 1.55;
}
.qp-login-feature {
    display: flex;
    gap: 10px;
    align-items: flex-start;
    margin-top: 0.95rem;
    font-size: 0.86rem;
    color: #E2E8F0;
}
.qp-dot {
    width: 8px;
    height: 8px;
    border-radius: 50%;
    background: #60A5FA;
    margin-top: 6px;
    flex-shrink: 0;
}

/* Activity feed item */
.qp-activity-row {
    padding: 0.72rem 0.2rem;
    border-bottom: 1px solid #F1F5F9;
}
.qp-activity-row:last-child {
    border-bottom: none;
}
.qp-activity-head {
    display: flex;
    justify-content: space-between;
    align-items: center;
    gap: 8px;
}
.qp-activity-action {
    font-size: 0.84rem;
    font-weight: 600;
    color: #0F1F3D;
}
.qp-activity-tag {
    font-size: 0.69rem;
    font-weight: 600;
    padding: 2px 8px;
    border-radius: 999px;
    background: #EFF6FF;
    color: #1D4ED8;
    border: 1px solid #DBEAFE;
}
.qp-activity-detail {
    font-size: 0.82rem;
    color: #475569;
    margin-top: 3px;
}
.qp-activity-meta {
    font-size: 0.73rem;
    color: #94A3B8;
    margin-top: 3px;
}

/* Roadmap cards */
.qp-roadmap-row {
    display: flex;
    justify-content: space-between;
    align-items: flex-start;
    gap: 14px;
    padding: 0.85rem 1rem;
    border: 1px solid #E2E8F0;
    border-radius: 10px;
    background: #FFFFFF;
    margin-bottom: 0.65rem;
}
.qp-roadmap-phase {
    font-size: 0.74rem;
    font-weight: 700;
    text-transform: uppercase;
    color: #2563EB;
    letter-spacing: 0.04em;
}
.qp-roadmap-title {
    font-size: 0.95rem;
    font-weight: 600;
    color: #0F1F3D;
    margin-top: 2px;
}
.qp-roadmap-desc {
    font-size: 0.82rem;
    color: #64748B;
    margin-top: 3px;
}

/* Primary button polish */
.stButton > button[kind="primary"] {
    background-color: #2563EB;
    border-color: #2563EB;
    color: #FFFFFF;
    border-radius: 8px;
    font-weight: 600;
}
.stButton > button[kind="primary"]:hover {
    background-color: #1D4ED8;
    border-color: #1D4ED8;
}
section[data-testid="stSidebar"] .stButton > button {
    background-color: rgba(255, 255, 255, 0.1);
    border: 1px solid rgba(255, 255, 255, 0.22);
    color: #FFFFFF;
    border-radius: 8px;
}
section[data-testid="stSidebar"] .stButton > button:hover {
    background-color: rgba(255, 255, 255, 0.18);
    border-color: rgba(255, 255, 255, 0.35);
}
</style>
"""
