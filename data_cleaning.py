"""
RetailPulse - Data Upload, Profiling, Validation, and Cleaning Module.

Handles CSV ingestion with encoding fallback, schema validation, data quality
auditing, transparent cleaning operations (logging every transformation and row
removal), and Power BI-ready CSV export.
"""

from __future__ import annotations

import io
import re
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, BinaryIO

import numpy as np
import pandas as pd

# Canonical Superstore column names
CANONICAL_COLUMNS: list[str] = [
    "Order ID",
    "Order Date",
    "Ship Date",
    "Customer ID",
    "Customer Name",
    "Segment",
    "Country",
    "City",
    "State",
    "Region",
    "Product ID",
    "Category",
    "Sub-Category",
    "Product Name",
    "Sales",
    "Quantity",
    "Discount",
    "Profit",
]

# Minimum required columns for core analytics
REQUIRED_COLUMNS: list[str] = [
    "Order ID",
    "Order Date",
    "Region",
    "Category",
    "Product Name",
    "Sales",
    "Quantity",
    "Profit",
]

NUMERIC_COLUMNS: list[str] = ["Sales", "Quantity", "Discount", "Profit"]
DATE_COLUMNS: list[str] = ["Order Date", "Ship Date"]
CATEGORICAL_COLUMNS: list[str] = [
    "Customer ID",
    "Customer Name",
    "Segment",
    "Country",
    "City",
    "State",
    "Region",
    "Product ID",
    "Category",
    "Sub-Category",
    "Product Name",
]

# Mapping of normalized keys (lowercase alphanumeric) to canonical column names
_COLUMN_ALIASES: dict[str, str] = {
    "orderid": "Order ID",
    "orderno": "Order ID",
    "orderdate": "Order Date",
    "shipdate": "Ship Date",
    "customerid": "Customer ID",
    "custid": "Customer ID",
    "customername": "Customer Name",
    "custname": "Customer Name",
    "segment": "Segment",
    "customersegment": "Segment",
    "country": "Country",
    "city": "City",
    "state": "State",
    "province": "State",
    "region": "Region",
    "productid": "Product ID",
    "prodid": "Product ID",
    "category": "Category",
    "subcategory": "Sub-Category",
    "productname": "Product Name",
    "itemname": "Product Name",
    "sales": "Sales",
    "revenue": "Sales",
    "amount": "Sales",
    "quantity": "Quantity",
    "qty": "Quantity",
    "discount": "Discount",
    "profit": "Profit",
}


@dataclass
class CleaningLogEntry:
    """Represents a single transparent cleaning action."""

    step: str
    column: str
    action: str
    rows_affected: int
    details: str


@dataclass
class DatasetProfile:
    """Summary profile of a DataFrame before or after cleaning."""

    rows: int
    columns: int
    duplicate_rows: int
    total_missing_cells: int
    missing_by_column: dict[str, int]
    dtypes: dict[str, str]
    invalid_values: dict[str, int]
    date_range: tuple[str, str] | None = None
    total_sales: float | None = None
    total_profit: float | None = None


@dataclass
class CleaningResult:
    """Complete output of the RetailPulse cleaning pipeline."""

    cleaned_df: pd.DataFrame
    before_profile: DatasetProfile
    after_profile: DatasetProfile
    logs: list[CleaningLogEntry] = field(default_factory=list)
    validation_errors: list[str] = field(default_factory=list)
    is_valid: bool = True


def _normalize_col_key(name: str) -> str:
    return re.sub(r"[^a-z0-9]", "", str(name).strip().lower())


def standardize_column_names(df: pd.DataFrame) -> tuple[pd.DataFrame, dict[str, str]]:
    """
    Standardize column names by trimming whitespace and mapping known Superstore
    aliases to canonical names. Unrecognized columns are title-cased cleanly.
    """
    renamed: dict[str, str] = {}
    used_names: set[str] = set()

    for col in df.columns:
        raw_str = str(col).strip()
        key = _normalize_col_key(raw_str)
        target = _COLUMN_ALIASES.get(key)
        if target is None:
            # Clean spacing and preserve readability for extra columns
            target = re.sub(r"\s+", " ", raw_str)

        # Avoid accidental duplicate column names after standardization
        candidate = target
        counter = 2
        while candidate in used_names:
            candidate = f"{target}_{counter}"
            counter += 1
        used_names.add(candidate)
        renamed[col] = candidate

    standardized_df = df.rename(columns=renamed).copy()
    changes = {orig: new for orig, new in renamed.items() if str(orig) != new}
    return standardized_df, changes


def load_csv_safely(file_source: str | Path | BinaryIO) -> tuple[pd.DataFrame | None, str | None]:
    """
    Safely load a CSV from a path or uploaded file-like object with encoding
    fallbacks and graceful error messages.
    """
    encodings = ["utf-8", "utf-8-sig", "cp1252", "latin-1"]

    if isinstance(file_source, (str, Path)):
        path = Path(file_source)
        if not path.exists():
            return None, f"File not found: {path}"
        if path.stat().st_size == 0:
            return None, "The selected CSV file is empty (0 bytes)."
        raw_bytes = path.read_bytes()
    else:
        try:
            file_source.seek(0)
            raw_bytes = file_source.read()
            if hasattr(file_source, "seek"):
                file_source.seek(0)
        except Exception as exc:
            return None, f"Could not read uploaded file stream: {exc}"

    if not raw_bytes or len(raw_bytes.strip()) == 0:
        return None, "The uploaded file is empty."

    last_error = ""
    for enc in encodings:
        try:
            text = raw_bytes.decode(enc)
            df = pd.read_csv(io.StringIO(text), dtype=str, keep_default_na=True)
            if df.empty and len(df.columns) == 0:
                return None, "The CSV file contains no columns or data."
            if len(df) == 0:
                return None, "The CSV file has headers but contains 0 data rows."
            return df, None
        except UnicodeDecodeError as exc:
            last_error = f"Encoding {enc} failed: {exc}"
        except pd.errors.EmptyDataError:
            return None, "The CSV file contains no parseable data."
        except pd.errors.ParserError as exc:
            return None, f"Malformed CSV structure: {exc}"
        except Exception as exc:
            return None, f"Unexpected error reading CSV: {exc}"

    return None, f"Unable to decode file with supported encodings ({', '.join(encodings)}). {last_error}"


def validate_required_columns(df: pd.DataFrame) -> tuple[bool, list[str], pd.DataFrame]:
    """
    Standardize column headers temporarily to check whether all required
    retail columns are present. Returns (is_valid, missing_columns, standardized_df).
    """
    std_df, _ = standardize_column_names(df)
    missing = [col for col in REQUIRED_COLUMNS if col not in std_df.columns]
    return len(missing) == 0, missing, std_df


def _parse_numeric_series(series: pd.Series) -> pd.Series:
    """Convert strings like '$1,234.50', '(45.20)', or ' 12% ' to numeric floats."""
    cleaned = series.astype(str).str.strip()
    # Handle accounting parentheses e.g. ($123.45) -> -123.45
    cleaned = cleaned.str.replace(r"^\((.*)\)$", r"-\1", regex=True)
    # Remove currency symbols, commas, spaces, percent signs
    cleaned = cleaned.str.replace(r"[$€£,\s]", "", regex=True)
    is_pct = cleaned.str.endswith("%", na=False)
    cleaned = cleaned.str.rstrip("%")
    # Treat common null markers as NaN
    cleaned = cleaned.replace(
        {"": np.nan, "nan": np.nan, "None": np.nan, "NULL": np.nan, "null": np.nan, "N/A": np.nan, "na": np.nan, "-": np.nan}
    )
    numeric = pd.to_numeric(cleaned, errors="coerce")
    # If percentage notation was present (e.g. "20%"), normalize to decimal 0.20
    numeric = np.where(is_pct & numeric.notna() & (numeric > 1), numeric / 100.0, numeric)
    return pd.Series(numeric, index=series.index, dtype="float64")


def _parse_date_series(series: pd.Series) -> pd.Series:
    """Parse mixed date formats reliably into pandas Timestamp."""
    cleaned = series.astype(str).str.strip()
    cleaned = cleaned.replace(
        {"": np.nan, "nan": np.nan, "None": np.nan, "NULL": np.nan, "null": np.nan, "N/A": np.nan, "NaT": np.nan}
    )
    # Pandas 2.x mixed date parsing handles heterogeneous formats per element
    try:
        parsed = pd.to_datetime(cleaned, format="mixed", errors="coerce")
    except Exception:
        parsed = pd.to_datetime(cleaned, errors="coerce")
    return parsed


def profile_dataframe(df: pd.DataFrame, is_raw: bool = True) -> DatasetProfile:
    """Compute a detailed quality profile of the dataset."""
    missing_by_col = {col: int(df[col].isna().sum()) for col in df.columns}
    # For raw string-loaded CSVs, also count whitespace-only strings as missing
    if is_raw:
        for col in df.columns:
            if pd.api.types.is_string_dtype(df[col]) or pd.api.types.is_object_dtype(df[col]):
                blank_count = int((df[col].dropna().astype(str).str.strip() == "").sum())
                missing_by_col[col] += blank_count

    invalid_values: dict[str, int] = {}

    for col in DATE_COLUMNS:
        if col in df.columns:
            non_null = df[col].dropna()
            if is_raw:
                non_null = non_null[non_null.astype(str).str.strip() != ""]
                parsed = _parse_date_series(non_null)
                invalid_cnt = int(parsed.isna().sum())
            else:
                invalid_cnt = int(pd.to_datetime(df[col], errors="coerce").isna().sum())
            if invalid_cnt > 0:
                invalid_values[f"Invalid {col}"] = invalid_cnt

    for col in NUMERIC_COLUMNS:
        if col in df.columns:
            if is_raw:
                non_null = df[col].dropna()
                non_null = non_null[non_null.astype(str).str.strip() != ""]
                parsed_num = _parse_numeric_series(non_null)
                invalid_cnt = int(parsed_num.isna().sum())
                if invalid_cnt > 0:
                    invalid_values[f"Non-numeric {col}"] = invalid_cnt
            else:
                parsed_num = pd.to_numeric(df[col], errors="coerce")

            if col == "Quantity":
                bad_qty = int((parsed_num <= 0).sum())
                if bad_qty > 0:
                    invalid_values["Quantity <= 0"] = bad_qty
            elif col == "Sales":
                neg_sales = int((parsed_num < 0).sum())
                if neg_sales > 0:
                    invalid_values["Negative Sales"] = neg_sales
            elif col == "Discount":
                bad_disc = int(((parsed_num < 0) | (parsed_num > 1)).sum())
                if bad_disc > 0:
                    invalid_values["Discount out of [0, 1]"] = bad_disc

    date_range = None
    if "Order Date" in df.columns and not is_raw:
        valid_dates = pd.to_datetime(df["Order Date"], errors="coerce").dropna()
        if not valid_dates.empty:
            date_range = (valid_dates.min().strftime("%Y-%m-%d"), valid_dates.max().strftime("%Y-%m-%d"))

    total_sales = None
    total_profit = None
    if not is_raw:
        if "Sales" in df.columns:
            total_sales = float(pd.to_numeric(df["Sales"], errors="coerce").sum())
        if "Profit" in df.columns:
            total_profit = float(pd.to_numeric(df["Profit"], errors="coerce").sum())

    return DatasetProfile(
        rows=int(len(df)),
        columns=int(len(df.columns)),
        duplicate_rows=int(df.duplicated().sum()),
        total_missing_cells=int(sum(missing_by_col.values())),
        missing_by_column=missing_by_col,
        dtypes={col: str(dtype) for col, dtype in df.dtypes.items()},
        invalid_values=invalid_values,
        date_range=date_range,
        total_sales=total_sales,
        total_profit=total_profit,
    )


def clean_retail_data(
    raw_df: pd.DataFrame,
    remove_duplicates: bool = True,
    impute_categoricals: bool = True,
    drop_invalid_dates: bool = True,
    drop_non_positive_qty: bool = True,
    clamp_discount: bool = True,
) -> CleaningResult:
    """
    Execute the transparent RetailPulse cleaning pipeline.

    Every transformation and row removal is explicitly recorded in `CleaningResult.logs`
    so no record is ever silently dropped.
    """
    if raw_df is None or raw_df.empty:
        empty_prof = DatasetProfile(0, 0, 0, 0, {}, {}, {})
        return CleaningResult(
            cleaned_df=pd.DataFrame(),
            before_profile=empty_prof,
            after_profile=empty_prof,
            validation_errors=["Input dataset is empty."],
            is_valid=False,
        )

    logs: list[CleaningLogEntry] = []

    # 1. Standardize column names first so profiling maps consistently
    df, col_changes = standardize_column_names(raw_df)
    # Trim string whitespace across all text columns before before_profile
    for col in df.columns:
        if pd.api.types.is_string_dtype(df[col]) or pd.api.types.is_object_dtype(df[col]):
            df[col] = df[col].map(lambda x: x.strip() if isinstance(x, str) else x)
            df[col] = df[col].replace({"": np.nan, "nan": np.nan, "NULL": np.nan, "null": np.nan, "N/A": np.nan})

    before_profile = profile_dataframe(df, is_raw=True)

    # Validate required columns
    missing_req = [c for c in REQUIRED_COLUMNS if c not in df.columns]
    if missing_req:
        return CleaningResult(
            cleaned_df=df,
            before_profile=before_profile,
            after_profile=before_profile,
            logs=logs,
            validation_errors=[f"Missing required columns: {', '.join(missing_req)}"],
            is_valid=False,
        )

    if col_changes:
        logs.append(
            CleaningLogEntry(
                step="Column Standardization",
                column="Multiple Columns",
                action="Renamed / trimmed column headers",
                rows_affected=len(df),
                details="; ".join(f"'{k}' -> '{v}'" for k, v in col_changes.items()),
            )
        )

    # Ensure optional Superstore columns exist with safe defaults if absent
    if "Discount" not in df.columns:
        df["Discount"] = "0.0"
        logs.append(
            CleaningLogEntry(
                step="Schema Completion",
                column="Discount",
                action="Added missing optional column with default 0.0",
                rows_affected=len(df),
                details="Dataset did not include a Discount column; initialized to 0.0 for SQL & BI compatibility.",
            )
        )
    if "Segment" not in df.columns:
        df["Segment"] = "Consumer"
        logs.append(
            CleaningLogEntry(
                step="Schema Completion",
                column="Segment",
                action="Added missing optional column with default 'Consumer'",
                rows_affected=len(df),
                details="Dataset did not include a Segment column; initialized to 'Consumer'.",
            )
        )
    if "Sub-Category" not in df.columns:
        df["Sub-Category"] = "General"
        logs.append(
            CleaningLogEntry(
                step="Schema Completion",
                column="Sub-Category",
                action="Added missing optional column with default 'General'",
                rows_affected=len(df),
                details="Dataset did not include a Sub-Category column; initialized to 'General'.",
            )
        )
    if "Ship Date" not in df.columns:
        df["Ship Date"] = df["Order Date"]
        logs.append(
            CleaningLogEntry(
                step="Schema Completion",
                column="Ship Date",
                action="Copied Order Date to missing Ship Date",
                rows_affected=len(df),
                details="Dataset did not include Ship Date; mirrored Order Date.",
            )
        )

    # 2. Remove exact duplicate rows
    if remove_duplicates:
        dup_count = int(df.duplicated().sum())
        if dup_count > 0:
            df = df.drop_duplicates().reset_index(drop=True)
            logs.append(
                CleaningLogEntry(
                    step="Duplicate Removal",
                    column="All Columns",
                    action="Removed exact duplicate rows",
                    rows_affected=dup_count,
                    details=f"Dropped {dup_count} exact duplicate record(s) to prevent double-counting revenue.",
                )
            )

    # 3. Date format conversion & validation
    for date_col in DATE_COLUMNS:
        if date_col in df.columns:
            parsed = _parse_date_series(df[date_col])
            invalid_mask = parsed.isna()
            invalid_count = int(invalid_mask.sum())

            if date_col == "Order Date":
                if drop_invalid_dates and invalid_count > 0:
                    df = df.loc[~invalid_mask].copy()
                    parsed = parsed.loc[~invalid_mask]
                    logs.append(
                        CleaningLogEntry(
                            step="Date Conversion & Validation",
                            column=date_col,
                            action="Parsed dates and dropped unparseable Order Dates",
                            rows_affected=invalid_count,
                            details=f"Converted mixed formats to YYYY-MM-DD; removed {invalid_count} row(s) with missing or invalid Order Date.",
                        )
                    )
                else:
                    logs.append(
                        CleaningLogEntry(
                            step="Date Conversion",
                            column=date_col,
                            action="Standardized date format to datetime",
                            rows_affected=int(parsed.notna().sum()),
                            details="Converted Order Date values to standard datetime.",
                        )
                    )
                df[date_col] = parsed
            else:
                # Ship Date: if missing/invalid, impute with Order Date + median shipping delay if possible
                df[date_col] = parsed
                if invalid_count > 0 and "Order Date" in df.columns:
                    valid_delays = (df["Ship Date"] - df["Order Date"]).dt.days
                    median_delay = int(valid_delays[valid_delays >= 0].median()) if (valid_delays >= 0).any() else 3
                    df.loc[df[date_col].isna(), date_col] = df.loc[df[date_col].isna(), "Order Date"] + pd.Timedelta(
                        days=median_delay
                    )
                    logs.append(
                        CleaningLogEntry(
                            step="Date Imputation",
                            column=date_col,
                            action=f"Imputed missing/invalid Ship Dates using median lead time ({median_delay} days)",
                            rows_affected=invalid_count,
                            details=f"Preserved {invalid_count} order row(s) by estimating Ship Date from Order Date + {median_delay} days.",
                        )
                    )

    # Check Ship Date < Order Date anomaly
    if "Ship Date" in df.columns and "Order Date" in df.columns:
        inverted_mask = df["Ship Date"] < df["Order Date"]
        inverted_cnt = int(inverted_mask.sum())
        if inverted_cnt > 0:
            df.loc[inverted_mask, "Ship Date"] = df.loc[inverted_mask, "Order Date"]
            logs.append(
                CleaningLogEntry(
                    step="Date Consistency Fix",
                    column="Ship Date",
                    action="Corrected Ship Date earlier than Order Date",
                    rows_affected=inverted_cnt,
                    details=f"Found {inverted_cnt} row(s) where Ship Date preceded Order Date; aligned Ship Date to Order Date.",
                )
            )

    # 4. Numeric column conversion & invalid value handling
    for num_col in NUMERIC_COLUMNS:
        if num_col in df.columns:
            parsed_num = _parse_numeric_series(df[num_col])
            nan_count = int(parsed_num.isna().sum())
            df[num_col] = parsed_num

            if num_col in ("Sales", "Profit"):
                if nan_count > 0:
                    if num_col == "Sales":
                        # Sales is critical; drop rows with invalid/missing Sales
                        df = df.dropna(subset=["Sales"]).copy()
                        logs.append(
                            CleaningLogEntry(
                                step="Numeric Validation",
                                column="Sales",
                                action="Cleaned currency formatting & dropped invalid Sales rows",
                                rows_affected=nan_count,
                                details=f"Stripped currency symbols/commas; dropped {nan_count} row(s) with missing or non-numeric Sales.",
                            )
                        )
                    else:
                        # Impute missing Profit using category median margin or 0
                        df["Profit"] = df["Profit"].fillna(0.0)
                        logs.append(
                            CleaningLogEntry(
                                step="Numeric Imputation",
                                column="Profit",
                                action="Cleaned currency formatting & filled missing Profit with 0.0",
                                rows_affected=nan_count,
                                details=f"Filled {nan_count} missing/non-numeric Profit value(s) with 0.0 to retain transaction records.",
                            )
                        )
                else:
                    logs.append(
                        CleaningLogEntry(
                            step="Numeric Standardization",
                            column=num_col,
                            action="Converted to numeric float64",
                            rows_affected=len(df),
                            details=f"Parsed {num_col} into clean numeric format.",
                        )
                    )

            elif num_col == "Quantity":
                if nan_count > 0:
                    df["Quantity"] = df["Quantity"].fillna(1)
                    logs.append(
                        CleaningLogEntry(
                            step="Numeric Imputation",
                            column="Quantity",
                            action="Filled missing/non-numeric Quantity with 1",
                            rows_affected=nan_count,
                            details=f"Replaced {nan_count} missing/invalid Quantity value(s) with default 1.",
                        )
                    )
                bad_qty_mask = df["Quantity"] <= 0
                bad_qty_cnt = int(bad_qty_mask.sum())
                if bad_qty_cnt > 0:
                    if drop_non_positive_qty:
                        df = df.loc[~bad_qty_mask].copy()
                        logs.append(
                            CleaningLogEntry(
                                step="Invalid Value Removal",
                                column="Quantity",
                                action="Removed rows with Quantity <= 0",
                                rows_affected=bad_qty_cnt,
                                details=f"Dropped {bad_qty_cnt} invalid transaction(s) with zero or negative Quantity.",
                            )
                        )
                    else:
                        df.loc[bad_qty_mask, "Quantity"] = df.loc[bad_qty_mask, "Quantity"].abs().clip(lower=1)
                        logs.append(
                            CleaningLogEntry(
                                step="Invalid Value Correction",
                                column="Quantity",
                                action="Corrected non-positive Quantity to >= 1",
                                rows_affected=bad_qty_cnt,
                                details=f"Adjusted {bad_qty_cnt} row(s) with Quantity <= 0 to positive integer quantities.",
                            )
                        )
                df["Quantity"] = df["Quantity"].round().astype(int)

            elif num_col == "Discount":
                if nan_count > 0:
                    df["Discount"] = df["Discount"].fillna(0.0)
                    logs.append(
                        CleaningLogEntry(
                            step="Numeric Imputation",
                            column="Discount",
                            action="Filled missing/non-numeric Discount with 0.0",
                            rows_affected=nan_count,
                            details=f"Replaced {nan_count} missing/invalid Discount value(s) with 0.0.",
                        )
                    )
                # Normalize percentage-like discounts > 1 and <= 100 (e.g., 20 -> 0.20)
                pct_like_mask = (df["Discount"] > 1.0) & (df["Discount"] <= 100.0)
                pct_like_cnt = int(pct_like_mask.sum())
                if pct_like_cnt > 0:
                    df.loc[pct_like_mask, "Discount"] = df.loc[pct_like_mask, "Discount"] / 100.0
                    logs.append(
                        CleaningLogEntry(
                            step="Discount Normalization",
                            column="Discount",
                            action="Converted percentage-scale discounts (>1 and <=100) to decimal",
                            rows_affected=pct_like_cnt,
                            details=f"Normalized {pct_like_cnt} discount value(s) (e.g., 20 -> 0.20).",
                        )
                    )
                out_of_range_mask = (df["Discount"] < 0.0) | (df["Discount"] > 1.0)
                oor_cnt = int(out_of_range_mask.sum())
                if oor_cnt > 0 and clamp_discount:
                    df["Discount"] = df["Discount"].clip(lower=0.0, upper=1.0)
                    logs.append(
                        CleaningLogEntry(
                            step="Invalid Value Clamping",
                            column="Discount",
                            action="Clamped out-of-range Discounts to [0.0, 1.0]",
                            rows_affected=oor_cnt,
                            details=f"Clamped {oor_cnt} invalid discount value(s) outside [0, 1].",
                        )
                    )

    # Remove negative Sales if any (returns/corrupt rows)
    if "Sales" in df.columns:
        neg_sales_mask = df["Sales"] < 0
        neg_sales_cnt = int(neg_sales_mask.sum())
        if neg_sales_cnt > 0:
            df = df.loc[~neg_sales_mask].copy()
            logs.append(
                CleaningLogEntry(
                    step="Invalid Value Removal",
                    column="Sales",
                    action="Removed rows with negative Sales",
                    rows_affected=neg_sales_cnt,
                    details=f"Dropped {neg_sales_cnt} row(s) with negative Sales values.",
                )
            )

    # 5. Missing Order ID handling
    missing_oid = int(df["Order ID"].isna().sum())
    if missing_oid > 0:
        df = df.dropna(subset=["Order ID"]).copy()
        logs.append(
            CleaningLogEntry(
                step="Key Integrity",
                column="Order ID",
                action="Dropped rows missing Order ID",
                rows_affected=missing_oid,
                details=f"Removed {missing_oid} record(s) without an Order ID.",
            )
        )

    # 6. Categorical missing value handling
    if impute_categoricals:
        for cat_col in CATEGORICAL_COLUMNS:
            if cat_col in df.columns:
                miss_cnt = int(df[cat_col].isna().sum())
                if miss_cnt > 0:
                    fill_val = "Unknown Product" if cat_col == "Product Name" else "Unknown"
                    df[cat_col] = df[cat_col].fillna(fill_val)
                    logs.append(
                        CleaningLogEntry(
                            step="Categorical Imputation",
                            column=cat_col,
                            action=f"Imputed missing values with '{fill_val}'",
                            rows_affected=miss_cnt,
                            details=f"Filled {miss_cnt} missing {cat_col} entries with '{fill_val}' instead of dropping orders.",
                        )
                    )
                # Standardize text casing cleanly for grouping columns
                if cat_col in ("Region", "Category", "Sub-Category", "Segment", "Country"):
                    df[cat_col] = df[cat_col].astype(str).str.strip()

    # 7. Enrich with BI helper columns (helpful for Power BI & Dashboard)
    df = df.sort_values("Order Date").reset_index(drop=True)
    df["Order Year"] = df["Order Date"].dt.year.astype(int)
    df["Order Month"] = df["Order Date"].dt.strftime("%Y-%m")
    df["Month Name"] = df["Order Date"].dt.strftime("%b %Y")
    df["Quarter"] = "Q" + df["Order Date"].dt.quarter.astype(str) + " " + df["Order Date"].dt.year.astype(str)
    df["Profit Margin (%)"] = np.where(df["Sales"] > 0, (df["Profit"] / df["Sales"]) * 100.0, 0.0).round(2)
    df["Shipping Days"] = (df["Ship Date"] - df["Order Date"]).dt.days.astype(int)

    # Round currency metrics cleanly
    df["Sales"] = df["Sales"].round(2)
    df["Profit"] = df["Profit"].round(2)
    df["Discount"] = df["Discount"].round(4)

    after_profile = profile_dataframe(df, is_raw=False)
    validation_errors: list[str] = []
    if df.empty:
        validation_errors.append("All rows were removed during cleaning; no valid retail records remain.")

    return CleaningResult(
        cleaned_df=df,
        before_profile=before_profile,
        after_profile=after_profile,
        logs=logs,
        validation_errors=validation_errors,
        is_valid=len(validation_errors) == 0,
    )


def export_cleaned_csv(df: pd.DataFrame, output_path: str | Path) -> Path:
    """Export the cleaned, Power BI-ready DataFrame to CSV (ISO date strings)."""
    path = Path(output_path)
    path.parent.mkdir(parents=True, exist_ok=True)
    export_df = df.copy()
    for col in DATE_COLUMNS:
        if col in export_df.columns:
            export_df[col] = pd.to_datetime(export_df[col], errors="coerce").dt.strftime("%Y-%m-%d")
    export_df.to_csv(path, index=False, encoding="utf-8-sig")
    return path


def dataframe_to_csv_bytes(df: pd.DataFrame) -> bytes:
    """Serialize cleaned DataFrame to UTF-8-SIG CSV bytes for Streamlit download."""
    export_df = df.copy()
    for col in DATE_COLUMNS:
        if col in export_df.columns:
            export_df[col] = pd.to_datetime(export_df[col], errors="coerce").dt.strftime("%Y-%m-%d")
    return export_df.to_csv(index=False, encoding="utf-8-sig").encode("utf-8-sig")
