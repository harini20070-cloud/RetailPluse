"""
RetailPulse - Retail Sales Intelligence Platform
Main Streamlit Application.

Pages:
1. Overview
2. Upload Dataset
3. Data Cleaning
4. SQL Analytics
5. Sales Dashboard
6. Business Insights
7. Power BI Guide
8. About Project
"""

from __future__ import annotations

import html
from pathlib import Path

import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st

from data_cleaning import (
    CANONICAL_COLUMNS,
    REQUIRED_COLUMNS,
    CleaningResult,
    clean_retail_data,
    dataframe_to_csv_bytes,
    export_cleaned_csv,
    load_csv_safely,
    profile_dataframe,
    validate_required_columns,
)
from database import (
    DEFAULT_DB_PATH,
    RetailDatabaseError,
    database_has_sales_data,
    get_database_summary,
    save_cleaned_data_to_db,
)
from generate_sample_data import generate_sample_superstore_csv
from insights import InsightsReport, generate_business_insights
from sql_analysis import ANALYTICS_QUERIES, execute_analysis_query, run_all_analysis_queries

# -----------------------------------------------------------------------------
# Paths & Constants
# -----------------------------------------------------------------------------
BASE_DIR = Path(__file__).resolve().parent
RAW_SAMPLE_PATH = BASE_DIR / "data" / "raw" / "sample_superstore_dirty.csv"
PROCESSED_CSV_PATH = BASE_DIR / "data" / "processed" / "retailpulse_cleaned_powerbi.csv"
POWERBI_GUIDE_PATH = BASE_DIR / "powerbi" / "dashboard_guide.md"
POWERBI_DAX_PATH = BASE_DIR / "powerbi" / "dax_measures.md"

NAVY_PRIMARY = "#0F172A"
NAVY_ACCENT = "#1E3A8A"
BLUE_ACCENT = "#2563EB"
SKY_ACCENT = "#38BDF8"
EMERALD = "#10B981"
ROSE = "#EF4444"
AMBER = "#F59E0B"
SLATE = "#64748B"

PLOTLY_PALETTE = ["#1E3A8A", "#2563EB", "#0EA5E9", "#0F766E", "#6366F1", "#F59E0B"]

NAV_PAGES = [
    "Overview",
    "Upload Dataset",
    "Data Cleaning",
    "SQL Analytics",
    "Sales Dashboard",
    "Business Insights",
    "Power BI Guide",
    "About Project",
]


# -----------------------------------------------------------------------------
# Page Config & Custom SaaS Navy/White Styling
# -----------------------------------------------------------------------------
st.set_page_config(
    page_title="RetailPulse | Retail Sales Intelligence Platform",
    page_icon="📊",
    layout="wide",
    initial_sidebar_state="expanded",
)


def inject_custom_css() -> None:
    """Inject modern Navy & White SaaS BI styling."""
    st.markdown(
        """
        <style>
        /* Global Typography & Canvas */
        .stApp {
            background-color: #F8FAFC;
            color: #0F172A;
            font-family: 'Inter', -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, sans-serif;
        }
        .block-container {
            padding-top: 1.6rem;
            padding-bottom: 2.5rem;
            max-width: 1400px;
        }

        /* Sidebar Navy Theme */
        section[data-testid="stSidebar"] {
            background: linear-gradient(180deg, #0F172A 0%, #172554 100%);
            color: #F8FAFC;
            border-right: 1px solid #1E293B;
        }
        section[data-testid="stSidebar"] * {
            color: #E2E8F0;
        }
        section[data-testid="stSidebar"] .stRadio > div {
            gap: 0.28rem;
        }
        section[data-testid="stSidebar"] .stRadio label {
            background-color: rgba(255, 255, 255, 0.04);
            border-radius: 8px;
            padding: 0.48rem 0.75rem;
            border: 1px solid transparent;
            transition: all 0.15s ease;
        }
        section[data-testid="stSidebar"] .stRadio label:hover {
            background-color: rgba(59, 130, 246, 0.18);
            border-color: rgba(147, 197, 253, 0.35);
        }
        section[data-testid="stSidebar"] .stButton > button {
            background-color: #1E3A8A;
            color: #FFFFFF !important;
            border: 1px solid #3B82F6;
            border-radius: 8px;
            font-weight: 600;
        }
        section[data-testid="stSidebar"] .stButton > button:hover {
            background-color: #2563EB;
        }

        /* Hero Banner */
        .rp-hero {
            background: linear-gradient(135deg, #0F172A 0%, #1E3A8A 65%, #1D4ED8 100%);
            color: #FFFFFF;
            padding: 1.75rem 2rem;
            border-radius: 14px;
            box-shadow: 0 10px 25px rgba(15, 23, 42, 0.14);
            margin-bottom: 1.5rem;
        }
        .rp-hero h1 {
            color: #FFFFFF !important;
            font-size: 1.95rem;
            font-weight: 800;
            margin: 0 0 0.35rem 0;
            letter-spacing: -0.02em;
        }
        .rp-hero p {
            color: #DBEAFE;
            font-size: 1rem;
            margin: 0;
            line-height: 1.5;
        }

        /* Section Header */
        .rp-section-title {
            font-size: 1.25rem;
            font-weight: 700;
            color: #0F172A;
            margin: 0.25rem 0 0.75rem 0;
            padding-bottom: 0.35rem;
            border-bottom: 2px solid #E2E8F0;
        }

        /* KPI Cards */
        .rp-kpi-card {
            background: #FFFFFF;
            border: 1px solid #E2E8F0;
            border-top: 4px solid #1E3A8A;
            border-radius: 12px;
            padding: 1rem 1.15rem;
            box-shadow: 0 2px 8px rgba(15, 23, 42, 0.04);
            height: 100%;
        }
        .rp-kpi-label {
            font-size: 0.78rem;
            font-weight: 600;
            text-transform: uppercase;
            letter-spacing: 0.05em;
            color: #64748B;
            margin-bottom: 0.3rem;
        }
        .rp-kpi-value {
            font-size: 1.65rem;
            font-weight: 800;
            color: #0F172A;
            line-height: 1.2;
        }
        .rp-kpi-sub {
            font-size: 0.8rem;
            color: #475569;
            margin-top: 0.35rem;
        }
        .rp-kpi-pos { color: #059669; font-weight: 600; }
        .rp-kpi-neg { color: #DC2626; font-weight: 600; }

        /* Pipeline Step Cards */
        .rp-card {
            background: #FFFFFF;
            border: 1px solid #E2E8F0;
            border-radius: 12px;
            padding: 1.15rem 1.25rem;
            box-shadow: 0 2px 6px rgba(15, 23, 42, 0.04);
            margin-bottom: 0.9rem;
        }
        .rp-badge {
            display: inline-block;
            padding: 0.18rem 0.6rem;
            border-radius: 999px;
            font-size: 0.73rem;
            font-weight: 700;
            letter-spacing: 0.03em;
            text-transform: uppercase;
        }
        .rp-badge-navy { background: #DBEAFE; color: #1E3A8A; }
        .rp-badge-green { background: #D1FAE5; color: #065F46; }
        .rp-badge-amber { background: #FEF3C7; color: #92400E; }
        .rp-badge-red { background: #FEE2E2; color: #991B1B; }

        /* Insight Card */
        .rp-insight-card {
            background: #FFFFFF;
            border: 1px solid #E2E8F0;
            border-left: 5px solid #1E3A8A;
            border-radius: 12px;
            padding: 1.1rem 1.3rem;
            margin-bottom: 1rem;
            box-shadow: 0 2px 8px rgba(15, 23, 42, 0.04);
        }
        .rp-insight-card.critical { border-left-color: #DC2626; }
        .rp-insight-card.warning { border-left-color: #D97706; }
        .rp-insight-card.positive { border-left-color: #059669; }
        .rp-insight-finding {
            background: #F1F5F9;
            border-radius: 8px;
            padding: 0.7rem 0.9rem;
            margin: 0.55rem 0;
            font-size: 0.92rem;
            color: #0F172A;
        }
        .rp-insight-action {
            background: #ECFDF5;
            border: 1px solid #A7F3D0;
            border-radius: 8px;
            padding: 0.7rem 0.9rem;
            font-size: 0.92rem;
            color: #064E3B;
        }
        </style>
        """,
        unsafe_allow_html=True,
    )


def render_kpi_card(label: str, value: str, subtitle: str = "", accent_color: str = "#1E3A8A") -> None:
    """Render a crisp SaaS KPI card using safe escaped HTML."""
    safe_label = html.escape(label)
    safe_value = html.escape(value)
    safe_sub = html.escape(subtitle)
    st.markdown(
        f"""
        <div class="rp-kpi-card" style="border-top-color: {accent_color};">
            <div class="rp-kpi-label">{safe_label}</div>
            <div class="rp-kpi-value">{safe_value}</div>
            <div class="rp-kpi-sub">{safe_sub}</div>
        </div>
        """,
        unsafe_allow_html=True,
    )


def style_plotly_fig(fig: go.Figure, height: int = 380) -> go.Figure:
    """Apply consistent clean white/navy SaaS styling to Plotly charts."""
    fig.update_layout(
        height=height,
        paper_bgcolor="#FFFFFF",
        plot_bgcolor="#FFFFFF",
        font=dict(family="Inter, Segoe UI, sans-serif", color="#0F172A", size=12),
        title_font=dict(size=15, color="#0F172A"),
        margin=dict(l=20, r=20, t=48, b=24),
        legend=dict(orientation="h", yanchor="bottom", y=1.02, xanchor="right", x=1),
        xaxis=dict(showgrid=False, linecolor="#CBD5E1"),
        yaxis=dict(gridcolor="#E2E8F0", zerolinecolor="#CBD5E1"),
    )
    return fig


# -----------------------------------------------------------------------------
# Session State Initialization & Sample Data Bootstrap
# -----------------------------------------------------------------------------
def ensure_sample_csv_exists() -> Path:
    """Generate the built-in sample dataset if missing."""
    if not RAW_SAMPLE_PATH.exists():
        generate_sample_superstore_csv(RAW_SAMPLE_PATH)
    return RAW_SAMPLE_PATH


def load_and_bootstrap_sample(auto_clean_and_sync: bool = True) -> None:
    """Load built-in sample Superstore CSV and optionally run cleaning + DB sync."""
    sample_path = ensure_sample_csv_exists()
    raw_df, err = load_csv_safely(sample_path)
    if err or raw_df is None:
        st.error(f"Failed to load sample dataset: {err}")
        return

    st.session_state["raw_df"] = raw_df
    st.session_state["dataset_name"] = "sample_superstore_dirty.csv (Built-in Sample)"
    st.session_state["is_sample"] = True

    if auto_clean_and_sync:
        result = clean_retail_data(raw_df)
        st.session_state["cleaning_result"] = result
        if result.is_valid:
            st.session_state["cleaned_df"] = result.cleaned_df
            export_cleaned_csv(result.cleaned_df, PROCESSED_CSV_PATH)
            save_cleaned_data_to_db(result.cleaned_df, DEFAULT_DB_PATH)
            st.session_state["db_synced"] = True
    else:
        st.session_state["cleaning_result"] = None
        st.session_state["cleaned_df"] = None
        st.session_state["db_synced"] = False


def init_session_state() -> None:
    """Initialize application state on first page load."""
    if "initialized" not in st.session_state:
        st.session_state["initialized"] = True
        st.session_state["nav_page"] = "Overview"
        st.session_state["raw_df"] = None
        st.session_state["cleaned_df"] = None
        st.session_state["cleaning_result"] = None
        st.session_state["dataset_name"] = None
        st.session_state["is_sample"] = False
        st.session_state["db_synced"] = database_has_sales_data(DEFAULT_DB_PATH)
        load_and_bootstrap_sample(auto_clean_and_sync=True)


# -----------------------------------------------------------------------------
# Sidebar Navigation
# -----------------------------------------------------------------------------
def render_sidebar() -> str:
    """Render sidebar brand, navigation menu, and live pipeline status."""
    with st.sidebar:
        st.markdown(
            """
            <div style="padding: 0.4rem 0 0.8rem 0;">
                <div style="font-size: 1.5rem; font-weight: 800; color: #FFFFFF; letter-spacing: -0.02em;">
                    📊 RetailPulse
                </div>
                <div style="font-size: 0.78rem; color: #93C5FD; margin-top: 0.15rem;">
                    Retail Sales Intelligence Platform
                </div>
            </div>
            """,
            unsafe_allow_html=True,
        )

        selected_page = st.radio(
            "Navigation",
            NAV_PAGES,
            index=NAV_PAGES.index(st.session_state.get("nav_page", "Overview")),
            label_visibility="collapsed",
        )
        st.session_state["nav_page"] = selected_page

        st.markdown("---")
        st.markdown("**Pipeline Status**")

        ds_name = st.session_state.get("dataset_name") or "None loaded"
        raw_df = st.session_state.get("raw_df")
        cleaned_df = st.session_state.get("cleaned_df")
        db_synced = st.session_state.get("db_synced", False)

        st.caption(f"📁 Dataset: `{ds_name}`")
        if raw_df is not None:
            st.caption(f"• Raw Rows: **{len(raw_df):,}**")
        if cleaned_df is not None:
            st.caption(f"• Cleaned Rows: **{len(cleaned_df):,}**")
        else:
            st.caption("• Cleaned Rows: *Pending cleaning*")
        st.caption(f"• SQLite DB: {'✅ Synced' if db_synced else '⏳ Not synced'}")

        if st.button("🔄 Reset to Sample Dataset", use_container_width=True):
            load_and_bootstrap_sample(auto_clean_and_sync=True)
            st.rerun()

    return selected_page


# -----------------------------------------------------------------------------
# Page 1: Overview
# -----------------------------------------------------------------------------
def render_overview_page() -> None:
    st.markdown(
        """
        <div class="rp-hero">
            <h1>RetailPulse — Retail Sales Intelligence Platform</h1>
            <p>
                End-to-end data engineering, SQLite analytics, interactive Plotly visualization,
                and automated business intelligence for retail sales datasets.
            </p>
        </div>
        """,
        unsafe_allow_html=True,
    )

    cleaned_df: pd.DataFrame | None = st.session_state.get("cleaned_df")
    raw_df: pd.DataFrame | None = st.session_state.get("raw_df")
    db_info = get_database_summary(DEFAULT_DB_PATH)

    if cleaned_df is not None and not cleaned_df.empty:
        total_rev = float(cleaned_df["Sales"].sum())
        total_prof = float(cleaned_df["Profit"].sum())
        total_orders = int(cleaned_df["Order ID"].nunique())
        aov = total_rev / total_orders if total_orders > 0 else 0.0
        margin = (total_prof / total_rev * 100.0) if total_rev > 0 else 0.0

        c1, c2, c3, c4, c5 = st.columns(5)
        with c1:
            render_kpi_card("Total Revenue", f"${total_rev:,.2f}", "Active cleaned dataset")
        with c2:
            render_kpi_card(
                "Total Profit",
                f"${total_prof:,.2f}",
                f"{margin:.1f}% net margin",
                accent_color=EMERALD if total_prof >= 0 else ROSE,
            )
        with c3:
            render_kpi_card("Total Orders", f"{total_orders:,}", f"{len(cleaned_df):,} line items")
        with c4:
            render_kpi_card("Avg Order Value", f"${aov:,.2f}", "Per distinct Order ID")
        with c5:
            render_kpi_card(
                "SQLite Records",
                f"{db_info['rows']:,}",
                "Synced to sales table" if db_info["exists"] else "Sync pending",
                accent_color=BLUE_ACCENT,
            )
    else:
        st.info(
            "A raw dataset is loaded or awaiting upload. Visit **Upload Dataset** and **Data Cleaning** to process it into SQLite."
        )

    st.markdown("<div style='height: 1rem;'></div>", unsafe_allow_html=True)
    st.markdown('<div class="rp-section-title">Platform Architecture & Workflow</div>', unsafe_allow_html=True)

    col_a, col_b, col_c = st.columns(3)
    with col_a:
        st.markdown(
            """
            <div class="rp-card">
                <span class="rp-badge rp-badge-navy">Step 1 & 2</span>
                <h4 style="margin: 0.6rem 0 0.35rem 0;">Upload & Transparent Cleaning</h4>
                <p style="font-size: 0.9rem; color: #475569; margin: 0;">
                    Ingest any Superstore-style CSV, validate schema & types, detect missing/duplicate/invalid values,
                    and run an audited Python + Pandas cleaning pipeline with before/after statistics.
                </p>
            </div>
            """,
            unsafe_allow_html=True,
        )
    with col_b:
        st.markdown(
            """
            <div class="rp-card">
                <span class="rp-badge rp-badge-navy">Step 3 & 4</span>
                <h4 style="margin: 0.6rem 0 0.35rem 0;">SQLite Engine & Sales Dashboard</h4>
                <p style="font-size: 0.9rem; color: #475569; margin: 0;">
                    Persist cleaned transactions to an indexed SQLite database, run 15 parameterized analytical SQL queries,
                    and explore dynamic KPIs and 7+ interactive Plotly visualizations.
                </p>
            </div>
            """,
            unsafe_allow_html=True,
        )
    with col_c:
        st.markdown(
            """
            <div class="rp-card">
                <span class="rp-badge rp-badge-green">Step 5 & 6</span>
                <h4 style="margin: 0.6rem 0 0.35rem 0;">Automated BI & Power BI Export</h4>
                <p style="font-size: 0.9rem; color: #475569; margin: 0;">
                    Generate calculated insights separating observed numbers from recommended actions, plus export
                    Power BI-ready CSVs accompanied by copyable DAX measures and layout guides.
                </p>
            </div>
            """,
            unsafe_allow_html=True,
        )

    if raw_df is not None and cleaned_df is not None:
        st.markdown('<div class="rp-section-title">Active Dataset Snapshot</div>', unsafe_allow_html=True)
        d1, d2 = st.columns([2, 1])
        with d1:
            st.dataframe(cleaned_df.head(10), use_container_width=True)
        with d2:
            st.markdown(
                f"""
                <div class="rp-card">
                    <h4 style="margin-top:0;">Dataset Summary</h4>
                    <p style="margin:0.3rem 0;"><strong>Source:</strong> {html.escape(str(st.session_state.get('dataset_name', '')))}</p>
                    <p style="margin:0.3rem 0;"><strong>Raw Shape:</strong> {len(raw_df):,} rows × {len(raw_df.columns)} cols</p>
                    <p style="margin:0.3rem 0;"><strong>Cleaned Shape:</strong> {len(cleaned_df):,} rows × {len(cleaned_df.columns)} cols</p>
                    <p style="margin:0.3rem 0;"><strong>Date Span:</strong> {cleaned_df['Order Date'].min().strftime('%Y-%m-%d')} to {cleaned_df['Order Date'].max().strftime('%Y-%m-%d')}</p>
                    <p style="margin:0.3rem 0;"><strong>Regions:</strong> {', '.join(sorted(cleaned_df['Region'].unique()))}</p>
                    <p style="margin:0.3rem 0;"><strong>Categories:</strong> {', '.join(sorted(cleaned_df['Category'].unique()))}</p>
                </div>
                """,
                unsafe_allow_html=True,
            )


# -----------------------------------------------------------------------------
# Page 2: Upload Dataset
# -----------------------------------------------------------------------------
def render_upload_page() -> None:
    st.markdown('<div class="rp-section-title">Upload & Inspect Retail Sales CSV</div>', unsafe_allow_html=True)
    st.write(
        "Upload a retail sales CSV file (such as Superstore sales data). RetailPulse validates required columns, "
        "identifies data types, detects missing values and duplicates, and prepares the dataset for cleaning."
    )

    u_col1, u_col2 = st.columns([2, 1])
    with u_col1:
        uploaded_file = st.file_uploader(
            "Choose a Retail Sales CSV file",
            type=["csv"],
            help="Supports standard Superstore columns: Order ID, Order Date, Ship Date, Customer ID, Segment, Region, Category, Sub-Category, Product Name, Sales, Quantity, Discount, Profit.",
        )
    with u_col2:
        st.markdown("<div style='height: 1.65rem;'></div>", unsafe_allow_html=True)
        if st.button("📥 Load Built-in Sample Dirty CSV", use_container_width=True):
            load_and_bootstrap_sample(auto_clean_and_sync=False)
            st.success("Loaded built-in `sample_superstore_dirty.csv` (raw uncleaned state). Go to **Data Cleaning** next!")

    if uploaded_file is not None:
        file_sig = f"{uploaded_file.name}:{uploaded_file.size}"
        if st.session_state.get("last_uploaded_sig") != file_sig:
            raw_df, err = load_csv_safely(uploaded_file)
            if err or raw_df is None:
                st.error(f"Invalid CSV Upload: {err}")
                return
            st.session_state["last_uploaded_sig"] = file_sig
            st.session_state["raw_df"] = raw_df
            st.session_state["dataset_name"] = uploaded_file.name
            st.session_state["is_sample"] = False
            st.session_state["cleaned_df"] = None
            st.session_state["cleaning_result"] = None
            st.session_state["db_synced"] = False
            st.success(f"Successfully loaded `{uploaded_file.name}` ({len(raw_df):,} rows × {len(raw_df.columns)} columns).")

    raw_df: pd.DataFrame | None = st.session_state.get("raw_df")
    if raw_df is None or raw_df.empty:
        st.warning("No dataset loaded yet. Please upload a CSV or click 'Load Built-in Sample Dirty CSV'.")
        return

    # Validation & profiling
    is_valid, missing_req, std_preview_df = validate_required_columns(raw_df)
    profile = profile_dataframe(std_preview_df, is_raw=True)

    k1, k2, k3, k4 = st.columns(4)
    with k1:
        render_kpi_card("Total Rows", f"{profile.rows:,}", "Raw uploaded records")
    with k2:
        render_kpi_card("Total Columns", f"{profile.columns}", "Detected fields")
    with k3:
        render_kpi_card(
            "Missing Cells",
            f"{profile.total_missing_cells:,}",
            "Across all columns",
            accent_color=AMBER if profile.total_missing_cells > 0 else EMERALD,
        )
    with k4:
        render_kpi_card(
            "Duplicate Rows",
            f"{profile.duplicate_rows:,}",
            "Exact duplicate records",
            accent_color=ROSE if profile.duplicate_rows > 0 else EMERALD,
        )

    st.markdown("<div style='height: 0.9rem;'></div>", unsafe_allow_html=True)

    if is_valid:
        st.success("✅ Required sales columns validation passed (`Order ID`, `Order Date`, `Region`, `Category`, `Product Name`, `Sales`, `Quantity`, `Profit`).")
    else:
        st.error(
            f"❌ Missing required column(s): **{', '.join(missing_req)}**. "
            "Please upload a CSV containing these columns (case-insensitive Superstore aliases are supported)."
        )

    # Quick action to clean directly from upload page if desired
    if is_valid and st.session_state.get("cleaned_df") is None:
        if st.button("⚡ Clean Dataset & Sync to SQLite Now", type="primary"):
            result = clean_retail_data(raw_df)
            st.session_state["cleaning_result"] = result
            if result.is_valid:
                st.session_state["cleaned_df"] = result.cleaned_df
                export_cleaned_csv(result.cleaned_df, PROCESSED_CSV_PATH)
                save_cleaned_data_to_db(result.cleaned_df, DEFAULT_DB_PATH)
                st.session_state["db_synced"] = True
                st.success("Dataset cleaned, exported, and synced to SQLite! Explore **Data Cleaning**, **SQL Analytics**, or **Sales Dashboard**.")
            else:
                st.error("; ".join(result.validation_errors))

    tab_prev, tab_schema, tab_quality = st.tabs(["📄 Dataset Preview", "🧬 Columns & Data Types", "⚠️ Missing & Invalid Values"])

    with tab_prev:
        st.dataframe(raw_df.head(100), use_container_width=True)
        st.caption("Showing up to the first 100 raw rows.")

    with tab_schema:
        col_rows = []
        for col in std_preview_df.columns:
            inferred = "Date" if col in ("Order Date", "Ship Date") else ("Numeric" if col in ("Sales", "Quantity", "Discount", "Profit") else "Text / Categorical")
            col_rows.append(
                {
                    "Standardized Column": col,
                    "Raw pandas dtype": str(std_preview_df[col].dtype),
                    "Target Analytics Type": inferred,
                    "Required": "Yes" if col in REQUIRED_COLUMNS else ("Superstore Standard" if col in CANONICAL_COLUMNS else "Extra"),
                    "Non-Null Count": int(std_preview_df[col].notna().sum()),
                    "Missing Count": profile.missing_by_column.get(col, 0),
                }
            )
        st.dataframe(pd.DataFrame(col_rows), use_container_width=True, hide_index=True)

    with tab_quality:
        miss_df = pd.DataFrame(
            [{"Column": k, "Missing Count": v} for k, v in profile.missing_by_column.items() if v > 0]
        )
        q1, q2 = st.columns(2)
        with q1:
            st.markdown("**Missing Values by Column**")
            if miss_df.empty:
                st.success("No missing values detected.")
            else:
                st.dataframe(miss_df, use_container_width=True, hide_index=True)
        with q2:
            st.markdown("**Invalid Value Checks**")
            if not profile.invalid_values:
                st.success("No invalid dates or malformed numeric values detected.")
            else:
                inv_df = pd.DataFrame(
                    [{"Issue": k, "Count": v} for k, v in profile.invalid_values.items()]
                )
                st.dataframe(inv_df, use_container_width=True, hide_index=True)


# -----------------------------------------------------------------------------
# Page 3: Data Cleaning
# -----------------------------------------------------------------------------
def render_cleaning_page() -> None:
    st.markdown('<div class="rp-section-title">Data Cleaning & Quality Audit</div>', unsafe_allow_html=True)
    st.write(
        "Configure cleaning rules and execute the Python + Pandas pipeline. Every transformation, imputation, "
        "and row removal is logged transparently—RetailPulse never silently drops records."
    )

    raw_df: pd.DataFrame | None = st.session_state.get("raw_df")
    if raw_df is None or raw_df.empty:
        st.warning("No dataset loaded. Upload a CSV on **Upload Dataset** first.")
        return

    with st.expander("⚙️ Cleaning Pipeline Options", expanded=True):
        c1, c2, c3 = st.columns(3)
        with c1:
            opt_dedup = st.checkbox("Remove exact duplicate rows", value=True)
            opt_impute_cat = st.checkbox("Impute missing categoricals ('Unknown')", value=True)
        with c2:
            opt_drop_dates = st.checkbox("Drop rows with unparseable Order Date", value=True)
            opt_drop_qty = st.checkbox("Drop rows with Quantity <= 0", value=True)
        with c3:
            opt_clamp_disc = st.checkbox("Normalize & clamp Discount to [0, 1]", value=True)

        run_btn = st.button("🧹 Run Data Cleaning & Save to SQLite", type="primary")

    if run_btn or st.session_state.get("cleaning_result") is None:
        result = clean_retail_data(
            raw_df,
            remove_duplicates=opt_dedup,
            impute_categoricals=opt_impute_cat,
            drop_invalid_dates=opt_drop_dates,
            drop_non_positive_qty=opt_drop_qty,
            clamp_discount=opt_clamp_disc,
        )
        st.session_state["cleaning_result"] = result
        if result.is_valid:
            st.session_state["cleaned_df"] = result.cleaned_df
            export_cleaned_csv(result.cleaned_df, PROCESSED_CSV_PATH)
            try:
                save_cleaned_data_to_db(result.cleaned_df, DEFAULT_DB_PATH)
                st.session_state["db_synced"] = True
                if run_btn:
                    st.success("Cleaning completed, Power BI CSV updated, and SQLite database synced!")
            except RetailDatabaseError as exc:
                st.error(f"Cleaning succeeded, but database sync failed: {exc}")
        else:
            st.session_state["cleaned_df"] = None
            st.session_state["db_synced"] = False

    result: CleaningResult | None = st.session_state.get("cleaning_result")
    if result is None:
        return

    if not result.is_valid:
        for err in result.validation_errors:
            st.error(err)
        return

    before = result.before_profile
    after = result.after_profile

    st.markdown('<div class="rp-section-title">Before vs. After Cleaning Statistics</div>', unsafe_allow_html=True)
    comp_df = pd.DataFrame(
        [
            {"Metric": "Total Rows", "Before Cleaning": f"{before.rows:,}", "After Cleaning": f"{after.rows:,}", "Delta": f"{after.rows - before.rows:+,}"},
            {"Metric": "Total Columns", "Before Cleaning": str(before.columns), "After Cleaning": str(after.columns), "Delta": f"{after.columns - before.columns:+d} (enriched BI cols)"},
            {"Metric": "Duplicate Rows", "Before Cleaning": f"{before.duplicate_rows:,}", "After Cleaning": f"{after.duplicate_rows:,}", "Delta": f"{after.duplicate_rows - before.duplicate_rows:+,}"},
            {"Metric": "Missing Cells", "Before Cleaning": f"{before.total_missing_cells:,}", "After Cleaning": f"{after.total_missing_cells:,}", "Delta": f"{after.total_missing_cells - before.total_missing_cells:+,}"},
            {"Metric": "Invalid Values Flagged", "Before Cleaning": f"{sum(before.invalid_values.values()):,}", "After Cleaning": f"{sum(after.invalid_values.values()):,}", "Delta": f"{sum(after.invalid_values.values()) - sum(before.invalid_values.values()):+,}"},
            {"Metric": "Order Date Range", "Before Cleaning": "Mixed / Unparsed", "After Cleaning": f"{after.date_range[0]} to {after.date_range[1]}" if after.date_range else "N/A", "Delta": "ISO YYYY-MM-DD"},
            {"Metric": "Validated Total Revenue", "Before Cleaning": "Unparsed Strings", "After Cleaning": f"${after.total_sales:,.2f}" if after.total_sales is not None else "N/A", "Delta": "Numeric float64"},
            {"Metric": "Validated Total Profit", "Before Cleaning": "Unparsed Strings", "After Cleaning": f"${after.total_profit:,.2f}" if after.total_profit is not None else "N/A", "Delta": "Numeric float64"},
        ]
    )
    st.dataframe(comp_df, use_container_width=True, hide_index=True)

    st.markdown('<div class="rp-section-title">Transparent Cleaning Audit Log</div>', unsafe_allow_html=True)
    if result.logs:
        log_df = pd.DataFrame(
            [
                {
                    "Step": entry.step,
                    "Column": entry.column,
                    "Action Taken": entry.action,
                    "Rows Affected": entry.rows_affected,
                    "Explanation": entry.details,
                }
                for entry in result.logs
            ]
        )
        st.dataframe(log_df, use_container_width=True, hide_index=True)
    else:
        st.info("Dataset was already clean—no modifications were required.")

    st.markdown('<div class="rp-section-title">Export Cleaned & Power BI-Ready Dataset</div>', unsafe_allow_html=True)
    dl1, dl2 = st.columns([1, 2])
    with dl1:
        csv_bytes = dataframe_to_csv_bytes(result.cleaned_df)
        st.download_button(
            label="⬇️ Download Cleaned CSV (Power BI Ready)",
            data=csv_bytes,
            file_name="retailpulse_cleaned_powerbi.csv",
            mime="text/csv",
            type="primary",
        )
    with dl2:
        st.caption(f"Also saved locally to `{PROCESSED_CSV_PATH}` with ISO dates and pre-computed Year, Month, Quarter, Profit Margin %, and Shipping Days columns.")

    with st.expander("Preview Cleaned Dataset (Top 50 Rows)"):
        st.dataframe(result.cleaned_df.head(50), use_container_width=True)


# -----------------------------------------------------------------------------
# Page 4: SQL Analytics
# -----------------------------------------------------------------------------
def render_sql_page() -> None:
    st.markdown('<div class="rp-section-title">SQLite Database & SQL Analytics</div>', unsafe_allow_html=True)

    if not database_has_sales_data(DEFAULT_DB_PATH):
        st.warning("No cleaned sales data found in SQLite yet. Please clean your dataset on **Data Cleaning** first.")
        return

    db_summary = get_database_summary(DEFAULT_DB_PATH)
    cleaned_df: pd.DataFrame | None = st.session_state.get("cleaned_df")

    with st.expander("🗄️ SQLite Database Schema & Connection Info", expanded=False):
        st.write(f"**Database Path:** `{db_summary['db_path']}` | **Table:** `sales` | **Rows:** `{db_summary['rows']:,}`")
        st.dataframe(pd.DataFrame(db_summary["columns"]), use_container_width=True, hide_index=True)

    # Parameterized SQL filters (SQL-injection safe)
    start_date_str = None
    end_date_str = None
    sel_regions: list[str] | None = None
    sel_categories: list[str] | None = None
    sel_segments: list[str] | None = None

    if cleaned_df is not None and not cleaned_df.empty:
        with st.expander("🔍 Parameterized SQL Filters (Optional — uses safe `?` bindings)", expanded=False):
            min_d = cleaned_df["Order Date"].min().date()
            max_d = cleaned_df["Order Date"].max().date()
            f1, f2, f3, f4 = st.columns(4)
            with f1:
                date_rng = st.date_input("Order Date Range", value=(min_d, max_d), min_value=min_d, max_value=max_d, key="sql_date_range")
                if isinstance(date_rng, (tuple, list)) and len(date_rng) == 2:
                    start_date_str = date_rng[0].strftime("%Y-%m-%d")
                    end_date_str = date_rng[1].strftime("%Y-%m-%d")
            with f2:
                all_regs = sorted(cleaned_df["Region"].unique().tolist())
                sel_regions = st.multiselect("Region", all_regs, default=all_regs, key="sql_regions")
            with f3:
                all_cats = sorted(cleaned_df["Category"].unique().tolist())
                sel_categories = st.multiselect("Category", all_cats, default=all_cats, key="sql_cats")
            with f4:
                all_segs = sorted(cleaned_df["Segment"].unique().tolist())
                sel_segments = st.multiselect("Segment", all_segs, default=all_segs, key="sql_segs")

            if not sel_regions or not sel_categories or not sel_segments:
                st.warning("Select at least one Region, Category, and Segment to execute SQL queries.")
                return

    all_results = run_all_analysis_queries(
        db_path=DEFAULT_DB_PATH,
        start_date=start_date_str,
        end_date=end_date_str,
        regions=sel_regions,
        categories=sel_categories,
        segments=sel_segments,
    )

    # Top KPI summary powered directly by Queries 1-4
    rev_df = all_results["total_revenue"].df
    prof_df = all_results["total_profit"].df
    ord_df = all_results["total_orders"].df
    aov_df = all_results["average_order_value"].df

    if not rev_df.empty and not prof_df.empty and not ord_df.empty and not aov_df.empty:
        rev_val = rev_df.iloc[0]["total_revenue"] or 0.0
        prof_val = prof_df.iloc[0]["total_profit"] or 0.0
        margin_val = prof_df.iloc[0]["profit_margin_pct"] or 0.0
        orders_val = int(ord_df.iloc[0]["total_orders"] or 0)
        aov_val = aov_df.iloc[0]["average_order_value"] or 0.0

        k1, k2, k3, k4 = st.columns(4)
        with k1:
            render_kpi_card("SQL Query 1: Total Revenue", f"${rev_val:,.2f}", f"{int(rev_df.iloc[0]['total_units_sold'] or 0):,} units sold")
        with k2:
            render_kpi_card("SQL Query 2: Total Profit", f"${prof_val:,.2f}", f"{margin_val:.2f}% margin", accent_color=EMERALD if prof_val >= 0 else ROSE)
        with k3:
            render_kpi_card("SQL Query 3: Total Orders", f"{orders_val:,}", f"{int(ord_df.iloc[0]['unique_customers'] or 0):,} unique customers")
        with k4:
            render_kpi_card("SQL Query 4: Avg Order Value", f"${aov_val:,.2f}", f"Max order: ${aov_df.iloc[0]['largest_order_value'] or 0:,.2f}")

    st.markdown("<div style='height: 1rem;'></div>", unsafe_allow_html=True)

    view_mode = st.radio(
        "Display Mode",
        ["Interactive Query Explorer (Single Query)", "Show All 15 SQL Queries & Result Tables"],
        horizontal=True,
    )

    if view_mode == "Interactive Query Explorer (Single Query)":
        titles = [q.title for q in ANALYTICS_QUERIES]
        selected_title = st.selectbox("Select Analytical SQL Query (1–15)", titles)
        spec = next(q for q in ANALYTICS_QUERIES if q.title == selected_title)
        res = all_results[spec.key]

        st.markdown(f"**Description:** {spec.description}")
        col_sql, col_tbl = st.columns([1, 1.35])
        with col_sql:
            st.markdown("**Executed SQLite Query**")
            st.code(res.sql_displayed, language="sql")
        with col_tbl:
            st.markdown("**Actual Query Result Table**")
            if res.error:
                st.error(res.error)
            elif res.df.empty:
                st.info("Query returned 0 rows for the current filter selection.")
            else:
                st.dataframe(res.df, use_container_width=True, hide_index=True)
                st.download_button(
                    label="⬇️ Download Query Result CSV",
                    data=res.df.to_csv(index=False).encode("utf-8"),
                    file_name=f"retailpulse_sql_{spec.key}.csv",
                    mime="text/csv",
                )
    else:
        for spec in ANALYTICS_QUERIES:
            res = all_results[spec.key]
            with st.expander(f"{spec.title} — {spec.description}", expanded=(spec.number >= 5 and spec.number <= 10)):
                c_left, c_right = st.columns([1, 1.35])
                with c_left:
                    st.code(res.sql_displayed, language="sql")
                with c_right:
                    if res.error:
                        st.error(res.error)
                    elif res.df.empty:
                        st.info("No matching rows.")
                    else:
                        st.dataframe(res.df, use_container_width=True, hide_index=True)


# -----------------------------------------------------------------------------
# Page 5: Sales Dashboard
# -----------------------------------------------------------------------------
def render_dashboard_page() -> None:
    st.markdown('<div class="rp-section-title">Interactive Sales Performance Dashboard</div>', unsafe_allow_html=True)

    cleaned_df: pd.DataFrame | None = st.session_state.get("cleaned_df")
    if cleaned_df is None or cleaned_df.empty:
        st.warning("No cleaned dataset available. Please upload and clean a CSV first.")
        return

    # Sidebar / Top Interactive Filters
    min_date = cleaned_df["Order Date"].min().date()
    max_date = cleaned_df["Order Date"].max().date()

    with st.container():
        f1, f2, f3, f4 = st.columns([1.2, 1, 1, 1])
        with f1:
            date_range = st.date_input(
                "📅 Date Range",
                value=(min_date, max_date),
                min_value=min_date,
                max_value=max_date,
                key="dash_date",
            )
        with f2:
            regions = sorted(cleaned_df["Region"].unique().tolist())
            sel_regions = st.multiselect("🌍 Region", regions, default=regions, key="dash_region")
        with f3:
            categories = sorted(cleaned_df["Category"].unique().tolist())
            sel_categories = st.multiselect("📦 Category", categories, default=categories, key="dash_category")
        with f4:
            segments = sorted(cleaned_df["Segment"].unique().tolist())
            sel_segments = st.multiselect("👥 Segment", segments, default=segments, key="dash_segment")

    if not isinstance(date_range, (tuple, list)) or len(date_range) != 2:
        st.info("Please select both a start and end date.")
        return

    start_dt = pd.Timestamp(date_range[0])
    end_dt = pd.Timestamp(date_range[1])

    filtered = cleaned_df[
        (cleaned_df["Order Date"] >= start_dt)
        & (cleaned_df["Order Date"] <= end_dt)
        & (cleaned_df["Region"].isin(sel_regions))
        & (cleaned_df["Category"].isin(sel_categories))
        & (cleaned_df["Segment"].isin(sel_segments))
    ].copy()

    if filtered.empty:
        st.warning("No transactions match the selected filters. Adjust your filter criteria to view charts.")
        return

    # Save filtered slice in session state for optional use in Business Insights
    st.session_state["filtered_dashboard_df"] = filtered

    # 5 KPI Cards
    total_rev = float(filtered["Sales"].sum())
    total_prof = float(filtered["Profit"].sum())
    total_orders = int(filtered["Order ID"].nunique())
    aov = total_rev / total_orders if total_orders > 0 else 0.0
    total_products = int(filtered["Product Name"].nunique())
    margin_pct = (total_prof / total_rev * 100.0) if total_rev > 0 else 0.0

    k1, k2, k3, k4, k5 = st.columns(5)
    with k1:
        render_kpi_card("Total Revenue", f"${total_rev:,.2f}", f"{int(filtered['Quantity'].sum()):,} units sold")
    with k2:
        render_kpi_card(
            "Total Profit",
            f"${total_prof:,.2f}",
            f"{margin_pct:.1f}% profit margin",
            accent_color=EMERALD if total_prof >= 0 else ROSE,
        )
    with k3:
        render_kpi_card("Total Orders", f"{total_orders:,}", f"{len(filtered):,} line items")
    with k4:
        render_kpi_card("Average Order Value", f"${aov:,.2f}", "Revenue per order")
    with k5:
        render_kpi_card("Total Products", f"{total_products:,}", f"{filtered['Sub-Category'].nunique()} sub-categories", accent_color=BLUE_ACCENT)

    st.markdown("<div style='height: 1rem;'></div>", unsafe_allow_html=True)

    # Row 1: Monthly Revenue Line Chart & Region-wise Sales Bar Chart
    c1, c2 = st.columns([1.4, 1])
    with c1:
        monthly_df = (
            filtered.groupby("Order Month", as_index=False)
            .agg(Revenue=("Sales", "sum"), Profit=("Profit", "sum"), Orders=("Order ID", "nunique"))
            .sort_values("Order Month")
        )
        fig_monthly = go.Figure()
        fig_monthly.add_trace(
            go.Scatter(
                x=monthly_df["Order Month"],
                y=monthly_df["Revenue"],
                mode="lines+markers",
                name="Revenue ($)",
                line=dict(color=NAVY_ACCENT, width=3),
                marker=dict(size=6),
                fill="tozeroy",
                fillcolor="rgba(30, 58, 138, 0.08)",
            )
        )
        fig_monthly.add_trace(
            go.Scatter(
                x=monthly_df["Order Month"],
                y=monthly_df["Profit"],
                mode="lines+markers",
                name="Profit ($)",
                line=dict(color=EMERALD, width=2.5, dash="dot"),
                marker=dict(size=5),
            )
        )
        fig_monthly.update_layout(title="Monthly Revenue & Profit Trend", xaxis_title="Month", yaxis_title="Amount ($)")
        st.plotly_chart(style_plotly_fig(fig_monthly, 390), use_container_width=True)

    with c2:
        reg_df = (
            filtered.groupby("Region", as_index=False)
            .agg(Revenue=("Sales", "sum"), Profit=("Profit", "sum"))
            .sort_values("Revenue", ascending=False)
        )
        fig_reg = px.bar(
            reg_df,
            x="Region",
            y=["Revenue", "Profit"],
            barmode="group",
            title="Region-Wise Sales & Profit",
            color_discrete_map={"Revenue": NAVY_ACCENT, "Profit": SKY_ACCENT},
        )
        fig_reg.update_layout(xaxis_title="Region", yaxis_title="Amount ($)", legend_title_text="")
        st.plotly_chart(style_plotly_fig(fig_reg, 390), use_container_width=True)

    # Row 2: Category-Wise Sales & Product Performance (Top 10)
    c3, c4 = st.columns([1, 1.3])
    with c3:
        cat_df = (
            filtered.groupby("Category", as_index=False)
            .agg(Revenue=("Sales", "sum"), Profit=("Profit", "sum"))
            .sort_values("Revenue", ascending=False)
        )
        fig_cat = px.bar(
            cat_df,
            x="Category",
            y="Revenue",
            color="Profit",
            text_auto="$.2s",
            title="Category-Wise Sales (Colored by Profit)",
            color_continuous_scale=["#EF4444", "#38BDF8", "#1E3A8A"],
        )
        fig_cat.update_layout(xaxis_title="Category", yaxis_title="Revenue ($)")
        st.plotly_chart(style_plotly_fig(fig_cat, 400), use_container_width=True)

    with c4:
        prod_df = (
            filtered.groupby("Product Name", as_index=False)
            .agg(Revenue=("Sales", "sum"), Profit=("Profit", "sum"), Units=("Quantity", "sum"))
            .sort_values("Revenue", ascending=False)
            .head(10)
            .sort_values("Revenue", ascending=True)
        )
        fig_prod = px.bar(
            prod_df,
            x="Revenue",
            y="Product Name",
            orientation="h",
            color="Profit",
            title="Top 10 Products Performance",
            color_continuous_scale=["#EF4444", "#93C5FD", "#1E3A8A"],
            hover_data=["Units", "Profit"],
        )
        fig_prod.update_layout(xaxis_title="Revenue ($)", yaxis_title="")
        st.plotly_chart(style_plotly_fig(fig_prod, 400), use_container_width=True)

    # Row 3: Profit & Loss Analysis (Sub-Category) + Sales Distribution + Customer Segment
    c5, c6, c7 = st.columns(3)
    with c5:
        sub_df = (
            filtered.groupby("Sub-Category", as_index=False)
            .agg(Revenue=("Sales", "sum"), Profit=("Profit", "sum"))
            .sort_values("Profit", ascending=True)
        )
        sub_df["Status"] = sub_df["Profit"].apply(lambda x: "Profitable" if x >= 0 else "Loss-Making")
        fig_pnl = px.bar(
            sub_df,
            x="Profit",
            y="Sub-Category",
            orientation="h",
            color="Status",
            title="Profit & Loss Analysis by Sub-Category",
            color_discrete_map={"Profitable": EMERALD, "Loss-Making": ROSE},
        )
        fig_pnl.update_layout(xaxis_title="Net Profit ($)", yaxis_title="", legend_title_text="")
        st.plotly_chart(style_plotly_fig(fig_pnl, 410), use_container_width=True)

    with c6:
        order_dist = filtered.groupby("Order ID", as_index=False)["Sales"].sum()
        fig_dist = px.histogram(
            order_dist,
            x="Sales",
            nbins=25,
            title="Order Sales Distribution",
            color_discrete_sequence=[BLUE_ACCENT],
        )
        fig_dist.update_layout(xaxis_title="Order Value ($)", yaxis_title="Order Count", showlegend=False)
        st.plotly_chart(style_plotly_fig(fig_dist, 410), use_container_width=True)

    with c7:
        seg_df = (
            filtered.groupby("Segment", as_index=False)
            .agg(Revenue=("Sales", "sum"), Profit=("Profit", "sum"), Orders=("Order ID", "nunique"))
            .sort_values("Revenue", ascending=False)
        )
        fig_seg = px.pie(
            seg_df,
            names="Segment",
            values="Revenue",
            hole=0.52,
            title="Customer Segment Revenue Share",
            color_discrete_sequence=PLOTLY_PALETTE,
        )
        fig_seg.update_traces(textposition="inside", textinfo="percent+label")
        st.plotly_chart(style_plotly_fig(fig_seg, 410), use_container_width=True)


# -----------------------------------------------------------------------------
# Page 6: Business Insights
# -----------------------------------------------------------------------------
def render_insights_page() -> None:
    st.markdown('<div class="rp-section-title">Automated Business Intelligence & Recommendations</div>', unsafe_allow_html=True)
    st.write(
        "Every insight below is dynamically computed from your active dataset—never hardcoded. "
        "**Calculated Findings** (observed metrics) are explicitly separated from **Suggested Business Actions**."
    )

    cleaned_df: pd.DataFrame | None = st.session_state.get("cleaned_df")
    if cleaned_df is None or cleaned_df.empty:
        st.warning("No cleaned dataset loaded. Upload and clean a CSV first.")
        return

    filtered_df: pd.DataFrame | None = st.session_state.get("filtered_dashboard_df")
    scope_options = ["Full Cleaned Dataset"]
    if filtered_df is not None and not filtered_df.empty and len(filtered_df) < len(cleaned_df):
        scope_options.append(f"Current Dashboard Filter Slice ({len(filtered_df):,} rows)")

    scope = st.radio("Analysis Scope", scope_options, horizontal=True)
    target_df = filtered_df if scope.startswith("Current Dashboard") and filtered_df is not None else cleaned_df

    report: InsightsReport = generate_business_insights(target_df)
    kpis = report.summary_kpis

    if kpis:
        k1, k2, k3, k4 = st.columns(4)
        with k1:
            render_kpi_card("Analyzed Revenue", f"${kpis['total_revenue']:,.2f}", f"{kpis['total_orders']:,} orders")
        with k2:
            render_kpi_card("Analyzed Profit", f"${kpis['total_profit']:,.2f}", f"{kpis['overall_margin']:.1f}% margin", accent_color=EMERALD if kpis["total_profit"] >= 0 else ROSE)
        with k3:
            render_kpi_card("Avg Order Value", f"${kpis['avg_order_value']:,.2f}", "Across analyzed scope")
        with k4:
            render_kpi_card("Loss-Making SKUs", f"{kpis['loss_making_products_count']:,}", "Products with net profit < $0", accent_color=ROSE if kpis["loss_making_products_count"] > 0 else EMERALD)

    st.markdown("<div style='height: 1rem;'></div>", unsafe_allow_html=True)

    for item in report.insights:
        badge_cls = {
            "positive": "rp-badge-green",
            "warning": "rp-badge-amber",
            "critical": "rp-badge-red",
            "info": "rp-badge-navy",
        }.get(item.severity, "rp-badge-navy")

        st.markdown(
            f"""
            <div class="rp-insight-card {html.escape(item.severity)}">
                <div style="display:flex; justify-content:space-between; align-items:center; flex-wrap:wrap; gap:0.5rem;">
                    <div>
                        <span class="rp-badge {badge_cls}">{html.escape(item.category_tag)}</span>
                        <span style="font-size:1.05rem; font-weight:700; color:#0F172A; margin-left:0.5rem;">
                            {html.escape(item.title)}
                        </span>
                    </div>
                    <span style="font-size:0.85rem; font-weight:700; color:#1E3A8A;">
                        {html.escape(item.supporting_metric)}
                    </span>
                </div>
                <div class="rp-insight-finding">
                    <strong>Calculated Finding:</strong> {html.escape(item.calculated_finding)}
                </div>
                <div class="rp-insight-action">
                    <strong>Suggested Business Action:</strong> {html.escape(item.suggested_action)}
                </div>
            </div>
            """,
            unsafe_allow_html=True,
        )

    tab_mom, tab_loss, tab_anom = st.tabs(["📈 Monthly Growth Table", "📉 Loss-Making Products", "🔎 Statistical Outliers"])
    with tab_mom:
        if not report.monthly_growth_df.empty:
            fig_mom = px.bar(
                report.monthly_growth_df.dropna(subset=["MoM Growth (%)"]),
                x="Order Month",
                y="MoM Growth (%)",
                title="Month-over-Month (MoM) Revenue Growth %",
                color="MoM Growth (%)",
                color_continuous_scale=["#EF4444", "#CBD5E1", "#10B981"],
            )
            st.plotly_chart(style_plotly_fig(fig_mom, 340), use_container_width=True)
            st.dataframe(report.monthly_growth_df, use_container_width=True, hide_index=True)

    with tab_loss:
        if report.loss_products_df.empty:
            st.success("No loss-making products detected in the current scope.")
        else:
            st.dataframe(report.loss_products_df, use_container_width=True, hide_index=True)

    with tab_anom:
        if report.unusual_months_df.empty:
            st.info("No monthly revenue anomalies exceeded |z-score| >= 1.5.")
        else:
            st.dataframe(report.unusual_months_df, use_container_width=True, hide_index=True)

    # Downloadable Executive Report
    md_lines = ["# RetailPulse Executive Business Intelligence Report\n"]
    for item in report.insights:
        md_lines.append(f"## {item.title} ({item.category_tag})\n")
        md_lines.append(f"- **Calculated Finding:** {item.calculated_finding}\n")
        md_lines.append(f"- **Suggested Business Action:** {item.suggested_action}\n\n")
    st.download_button(
        label="⬇️ Download Insights Executive Summary (.md)",
        data="\n".join(md_lines).encode("utf-8"),
        file_name="retailpulse_business_insights.md",
        mime="text/markdown",
    )


# -----------------------------------------------------------------------------
# Page 7: Power BI Guide
# -----------------------------------------------------------------------------
def render_powerbi_page() -> None:
    st.markdown('<div class="rp-section-title">Power BI Desktop Integration & DAX Guide</div>', unsafe_allow_html=True)
    st.info(
        "RetailPulse exports a Power BI-ready cleaned CSV (`data/processed/retailpulse_cleaned_powerbi.csv`) "
        "and provides verified DAX measures and modeling documentation. Because `.pbix` is a proprietary desktop binary format, "
        "no fake `.pbix` file is generated—use the steps below to build the Power BI report cleanly."
    )

    cleaned_df: pd.DataFrame | None = st.session_state.get("cleaned_df")
    if cleaned_df is not None and not cleaned_df.empty:
        c1, c2 = st.columns([1, 2])
        with c1:
            st.download_button(
                label="⬇️ Download Power BI-Ready CSV",
                data=dataframe_to_csv_bytes(cleaned_df),
                file_name="retailpulse_cleaned_powerbi.csv",
                mime="text/csv",
                type="primary",
            )
        with c2:
            st.caption(f"Local export path: `{PROCESSED_CSV_PATH}` ({len(cleaned_df):,} cleaned rows)")

    tab_guide, tab_dax = st.tabs(["📘 Dashboard & Modeling Guide", "🧮 Copyable DAX Measures"])
    with tab_guide:
        if POWERBI_GUIDE_PATH.exists():
            st.markdown(POWERBI_GUIDE_PATH.read_text(encoding="utf-8"))
        else:
            st.error("Missing `powerbi/dashboard_guide.md`.")
    with tab_dax:
        if POWERBI_DAX_PATH.exists():
            st.markdown(POWERBI_DAX_PATH.read_text(encoding="utf-8"))
        else:
            st.error("Missing `powerbi/dax_measures.md`.")


# -----------------------------------------------------------------------------
# Page 8: About Project
# -----------------------------------------------------------------------------
def render_about_page() -> None:
    st.markdown(
        """
        <div class="rp-hero">
            <h1>About RetailPulse</h1>
            <p>
                A full-stack Retail Sales Analytics & Business Intelligence platform engineered for a
                B.Tech Artificial Intelligence & Data Science portfolio.
            </p>
        </div>
        """,
        unsafe_allow_html=True,
    )

    c1, c2 = st.columns(2)
    with c1:
        st.markdown(
            """
            <div class="rp-card">
                <h4 style="margin-top:0;">Core Engineering Highlights</h4>
                <ul style="color:#334155; font-size:0.93rem; line-height:1.65;">
                    <li><strong>Real Data Pipeline:</strong> Supports uploading arbitrary Superstore-compatible CSVs with multi-encoding fallback and schema validation.</li>
                    <li><strong>Transparent Data Cleaning:</strong> Audits missing cells, duplicates, currency-formatted strings, mixed dates, and invalid quantities—never silently deleting rows.</li>
                    <li><strong>SQLite & SQL Analytics:</strong> Persists cleaned data to indexed SQLite tables and runs 15 parameterized analytical SQL queries safe from SQL injection.</li>
                    <li><strong>Dynamic BI & Anomaly Detection:</strong> Uses Z-score and IQR heuristics to detect outlier months, high-value orders, and discount-driven margin erosion.</li>
                    <li><strong>Power BI Interoperability:</strong> Exports enriched BI CSVs paired with Star Schema modeling steps and production DAX formulas.</li>
                </ul>
            </div>
            """,
            unsafe_allow_html=True,
        )
    with c2:
        st.markdown(
            """
            <div class="rp-card">
                <h4 style="margin-top:0;">Technology Stack & Project Structure</h4>
                <p style="color:#334155; font-size:0.93rem;">
                    <strong>Languages & Frameworks:</strong> Python 3.12, Pandas, NumPy, SQLite / SQL, Streamlit, Plotly, Pytest, Power BI (DAX), Git & GitHub.
                </p>
                <pre style="background:#F1F5F9; padding:0.75rem; border-radius:8px; font-size:0.8rem; color:#0F172A;">RetailPulse/
├── app.py
├── data_cleaning.py
├── database.py
├── sql_analysis.py
├── insights.py
├── generate_sample_data.py
├── requirements.txt
├── README.md
├── data/
│   ├── raw/
│   └── processed/
├── sql/analysis_queries.sql
├── powerbi/
│   ├── dax_measures.md
│   └── dashboard_guide.md
├── outputs/
└── tests/test_retailpulse.py</pre>
            </div>
            """,
            unsafe_allow_html=True,
        )


# -----------------------------------------------------------------------------
# Main Router
# -----------------------------------------------------------------------------
def main() -> None:
    inject_custom_css()
    init_session_state()
    page = render_sidebar()

    if page == "Overview":
        render_overview_page()
    elif page == "Upload Dataset":
        render_upload_page()
    elif page == "Data Cleaning":
        render_cleaning_page()
    elif page == "SQL Analytics":
        render_sql_page()
    elif page == "Sales Dashboard":
        render_dashboard_page()
    elif page == "Business Insights":
        render_insights_page()
    elif page == "Power BI Guide":
        render_powerbi_page()
    elif page == "About Project":
        render_about_page()


if __name__ == "__main__":
    main()
