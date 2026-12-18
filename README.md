# 📊 RetailPulse — Retail Sales Intelligence Platform

**RetailPulse** is a full-stack Retail Sales Analytics & Business Intelligence platform built with **Python, Pandas, NumPy, SQLite/SQL, Streamlit, Plotly, and Power BI**. Designed as a portfolio-ready Data Science & Analytics application, RetailPulse transforms raw retail CSV exports into audited clean datasets, indexed SQLite tables, 15 executable SQL analytics reports, interactive Plotly visualizations, and dynamically calculated business recommendations.

---

## 📌 Project Overview

Retail teams often struggle with fragmented spreadsheets containing inconsistent date formats, currency-formatted text fields, duplicate rows, and missing attributes. **RetailPulse** solves this with an end-to-end analytical pipeline:

1. **Ingest & Validate**: Upload Superstore-style CSVs (or explore using the built-in sample dataset) with encoding fallbacks and schema checks.
2. **Audit & Clean**: Standardize headers, convert mixed dates/currencies, handle missing/invalid records transparently, and compare Before vs. After metrics.
3. **Store & Query**: Persist cleaned transactions into a local SQLite database (`sales` table) and run 15 parameterized analytical SQL queries.
4. **Visualize & Recommend**: Explore dynamic KPI cards and 7 interactive Plotly charts, then inspect automated statistical findings and actionable business recommendations.
5. **Export to Power BI**: Download Power BI-ready CSV exports paired with Star Schema modeling steps and copyable DAX measures.

---

## ✨ Key Features

- **CSV Upload & Schema Validation (`Upload Dataset`)**
  - Supports standard Superstore columns (`Order ID`, `Order Date`, `Ship Date`, `Customer ID`, `Customer Name`, `Segment`, `Country`, `City`, `State`, `Region`, `Product ID`, `Category`, `Sub-Category`, `Product Name`, `Sales`, `Quantity`, `Discount`, `Profit`) plus common column name aliases.
  - Displays dataset preview, row/column dimensions, data types, missing values, duplicate counts, and graceful error handling for empty or malformed files.
- **Transparent Data Cleaning Pipeline (`Data Cleaning`)**
  - Parses mixed date formats (`YYYY-MM-DD`, `MM/DD/YYYY`, `DD-Mon-YYYY`), strips currency symbols and accounting negatives (`$1,234.50`, `($45.00)`), normalizes discount percentages, imputes missing categoricals, and removes exact duplicates.
  - Logs every transformation and row removal in an itemized **Cleaning Audit Log** alongside **Before vs. After** comparison metrics.
  - Exports Power BI-ready CSVs enriched with `Order Year`, `Order Month`, `Month Name`, `Quarter`, `Profit Margin (%)`, and `Shipping Days`.
- **SQLite Database & 15 Analytical SQL Queries (`SQL Analytics`)**
  - Stores cleaned data in an indexed SQLite `sales` table using parameterized `?` bindings (SQL-injection safe) and read-only query enforcement.
  - Includes both an interactive query explorer and a full-report view for all 15 retail SQL queries.
- **Interactive Sales Dashboard (`Sales Dashboard`)**
  - Clean Navy & White SaaS layout with 5 live KPI cards (**Total Revenue**, **Total Profit**, **Total Orders**, **Average Order Value**, **Total Products**) and 7 interactive Plotly charts.
  - Real-time **Date Range**, **Region**, **Category**, and **Segment** filters.
- **Automated Business Intelligence (`Business Insights`)**
  - Dynamically computes regional leaders/laggards, most profitable categories, top-selling & loss-making SKUs, MoM revenue growth, Z-score monthly outliers, IQR order outliers, and discount-driven margin erosion.
  - Separates **Calculated Findings** from **Suggested Business Actions**—zero hardcoded metrics.
- **Power BI Integration Pack (`Power BI Guide`)**
  - Provides a Power BI-ready CSV export, Star Schema (`DimDate`) setup instructions (`powerbi/dashboard_guide.md`), and reusable DAX formulas (`powerbi/dax_measures.md`).

---

## 🛠️ Technologies & Libraries Used

| Category | Tools & Libraries |
| :--- | :--- |
| **Programming Language** | Python 3.12 |
| **Data Processing** | `pandas` (`>=2.2.0`), `numpy` (`>=1.26.0`) |
| **Database & Querying** | SQLite (`sqlite3`), SQL |
| **Web UI & Visualization** | `streamlit` (`>=1.39.0`), `plotly` (`>=5.24.0`) |
| **BI Reporting** | Power BI Desktop (CSV + DAX Measures) |
| **Testing & Version Control** | `pytest` (`>=8.0.0`), Git & GitHub |

---

## 📁 Project Structure

```text
RetailPulse/
├── .streamlit/
│   └── config.toml                 # Navy & White Streamlit theme configuration
├── data/
│   ├── processed/
│   │   └── .gitkeep                # Destination for cleaned Power BI-ready CSV exports
│   └── raw/
│       └── sample_superstore_dirty.csv  # Built-in sample dataset with intentional data issues
├── outputs/
│   └── .gitkeep                    # Destination for local SQLite DB & query exports
├── powerbi/
│   ├── dashboard_guide.md          # Power BI Desktop import, modeling & layout guide
│   └── dax_measures.md             # Copyable DAX measures reference
├── sql/
│   └── analysis_queries.sql        # Standalone documented SQL script (Queries 1–15)
├── tests/
│   ├── conftest.py                 # Pytest path configuration
│   └── test_retailpulse.py         # Unit, SQL security, BI & Streamlit AppTest suite
├── .gitignore
├── app.py                          # Main Streamlit application & 8-page router
├── data_cleaning.py                # CSV ingestion, profiling, validation & cleaning pipeline
├── database.py                     # SQLite connection manager, schema, indexing & query guard
├── generate_sample_data.py         # Sample Superstore dataset generator
├── insights.py                     # Dynamic Business Intelligence & anomaly detection engine
├── README.md                       # Project documentation
├── requirements.txt                # Python dependencies
└── sql_analysis.py                 # 15 parameterized SQLite analytics queries
```

---

## ⚙️ Installation Steps

### 1. Clone the Repository
```bash
git clone https://github.com/harini20070-cloud/RetailPluse.git
cd RetailPulse
```

### 2. Create a Virtual Environment
```bash
python -m venv .venv
```
Activate the virtual environment:
- **Windows (PowerShell):**
  ```powershell
  .venv\Scripts\Activate.ps1
  ```
- **macOS / Linux:**
  ```bash
  source .venv/bin/activate
  ```

### 3. Install Dependencies
```bash
pip install -r requirements.txt
```

### 4. (Optional) Regenerate the Built-in Sample Dataset
`data/raw/sample_superstore_dirty.csv` is included and also auto-generated by `app.py` if missing. To regenerate it manually:
```bash
python generate_sample_data.py
```

---

## 🚀 Usage Instructions

### Launch the Streamlit Application
```bash
streamlit run app.py
```
Open **`http://localhost:8501`** in your browser.

### Recommended Workflow Inside the App
1. **Overview**: Review platform status and live dataset KPIs.
2. **Upload Dataset**: Upload your own retail sales `.csv` file (or load the built-in sample dirty CSV) to inspect schema, missing values, and duplicates.
3. **Data Cleaning**: Configure cleaning rules, inspect Before vs. After metrics and the Cleaning Audit Log, sync to SQLite, and download the Power BI-ready CSV.
4. **SQL Analytics**: Explore all 15 SQLite queries with optional parameterized filters and export any query result to CSV.
5. **Sales Dashboard**: Filter by Date Range, Region, Category, and Segment to update KPI cards and all 7 Plotly charts interactively.
6. **Business Insights**: Review calculated findings paired with actionable business recommendations and download a Markdown executive summary.
7. **Power BI Guide**: Follow the modeling instructions and copy DAX measures into Power BI Desktop.

### Run Automated Tests
```bash
pytest -v
```

---

## 🔒 Security & Data Integrity

- **No Hardcoded Secrets**: No API keys, passwords, or credentials are stored in the repository.
- **SQL Injection Prevention**: All dynamic filters use SQLite `?` parameter bindings, and `database.py` enforces read-only `SELECT` / `WITH` execution checks on analytical queries.
- **Auditability**: Every dropped or imputed record is explicitly documented in the cleaning log.

---

## 🔮 Future Improvements

- Time-series sales forecasting (Prophet / scikit-learn) for 90-day demand projections.
- RFM (Recency, Frequency, Monetary) customer segmentation clustering.
- Multi-currency normalization and optional PostgreSQL / DuckDB backend support.
