"""
RetailPulse - SQLite Database Layer.

Manages SQLite connections, schema initialization, safe data ingestion from
cleaned DataFrames, indexing, and parameterized query execution with full
SQL injection protection and error handling.
"""

from __future__ import annotations

import sqlite3
from contextlib import contextmanager
from pathlib import Path
from typing import Any, Iterator

import pandas as pd

DEFAULT_DB_PATH = Path(__file__).resolve().parent / "outputs" / "retailpulse.db"

# Canonical DataFrame column -> SQLite snake_case column mapping
DF_TO_SQL_COLUMNS: dict[str, str] = {
    "Order ID": "order_id",
    "Order Date": "order_date",
    "Ship Date": "ship_date",
    "Customer ID": "customer_id",
    "Customer Name": "customer_name",
    "Segment": "segment",
    "Country": "country",
    "City": "city",
    "State": "state",
    "Region": "region",
    "Product ID": "product_id",
    "Category": "category",
    "Sub-Category": "sub_category",
    "Product Name": "product_name",
    "Sales": "sales",
    "Quantity": "quantity",
    "Discount": "discount",
    "Profit": "profit",
    "Order Year": "order_year",
    "Order Month": "order_month",
    "Month Name": "month_name",
    "Quarter": "quarter",
    "Profit Margin (%)": "profit_margin_pct",
    "Shipping Days": "shipping_days",
}

SALES_TABLE_DDL = """
CREATE TABLE IF NOT EXISTS sales (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    order_id TEXT NOT NULL,
    order_date TEXT NOT NULL,
    ship_date TEXT,
    customer_id TEXT,
    customer_name TEXT,
    segment TEXT,
    country TEXT,
    city TEXT,
    state TEXT,
    region TEXT NOT NULL,
    product_id TEXT,
    category TEXT NOT NULL,
    sub_category TEXT,
    product_name TEXT NOT NULL,
    sales REAL NOT NULL,
    quantity INTEGER NOT NULL,
    discount REAL NOT NULL DEFAULT 0.0,
    profit REAL NOT NULL,
    order_year INTEGER,
    order_month TEXT,
    month_name TEXT,
    quarter TEXT,
    profit_margin_pct REAL,
    shipping_days INTEGER
);
"""

SALES_INDEXES = [
    "CREATE INDEX IF NOT EXISTS idx_sales_order_date ON sales(order_date);",
    "CREATE INDEX IF NOT EXISTS idx_sales_region ON sales(region);",
    "CREATE INDEX IF NOT EXISTS idx_sales_category ON sales(category);",
    "CREATE INDEX IF NOT EXISTS idx_sales_segment ON sales(segment);",
    "CREATE INDEX IF NOT EXISTS idx_sales_product ON sales(product_name);",
    "CREATE INDEX IF NOT EXISTS idx_sales_order_id ON sales(order_id);",
]


class RetailDatabaseError(Exception):
    """Raised when a database operation fails cleanly."""


@contextmanager
def get_connection(db_path: str | Path = DEFAULT_DB_PATH) -> Iterator[sqlite3.Connection]:
    """Context manager yielding a configured SQLite connection."""
    path = Path(db_path)
    path.parent.mkdir(parents=True, exist_ok=True)
    conn: sqlite3.Connection | None = None
    try:
        conn = sqlite3.connect(str(path), timeout=15.0)
        conn.row_factory = sqlite3.Row
        yield conn
    except sqlite3.Error as exc:
        raise RetailDatabaseError(f"SQLite connection error: {exc}") from exc
    finally:
        if conn is not None:
            conn.close()


def _prepare_sql_dataframe(cleaned_df: pd.DataFrame) -> pd.DataFrame:
    """Select and rename columns to match the SQLite `sales` schema."""
    if cleaned_df is None or cleaned_df.empty:
        raise RetailDatabaseError("Cannot load an empty DataFrame into SQLite.")

    df = cleaned_df.copy()

    # Ensure ISO date formatting for reliable SQLite lexical date comparisons
    for date_col in ("Order Date", "Ship Date"):
        if date_col in df.columns:
            df[date_col] = pd.to_datetime(df[date_col], errors="coerce").dt.strftime("%Y-%m-%d")

    sql_df = pd.DataFrame()
    for canonical_col, sql_col in DF_TO_SQL_COLUMNS.items():
        if canonical_col in df.columns:
            sql_df[sql_col] = df[canonical_col]
        else:
            sql_df[sql_col] = None

    return sql_df


def save_cleaned_data_to_db(
    cleaned_df: pd.DataFrame,
    db_path: str | Path = DEFAULT_DB_PATH,
    replace_existing: bool = True,
) -> dict[str, Any]:
    """
    Create/reset the `sales` table, insert cleaned retail records safely inside a
    transaction, and build indexes.
    """
    sql_df = _prepare_sql_dataframe(cleaned_df)

    try:
        with get_connection(db_path) as conn:
            cursor = conn.cursor()
            if replace_existing:
                cursor.execute("DROP TABLE IF EXISTS sales;")
            cursor.execute(SALES_TABLE_DDL)

            cols = list(sql_df.columns)
            placeholders = ", ".join(["?"] * len(cols))
            insert_sql = f"INSERT INTO sales ({', '.join(cols)}) VALUES ({placeholders});"

            records = [
                tuple(None if pd.isna(val) else val for val in row)
                for row in sql_df.itertuples(index=False, name=None)
            ]
            cursor.executemany(insert_sql, records)

            for idx_sql in SALES_INDEXES:
                cursor.execute(idx_sql)

            conn.commit()
            row_count = cursor.execute("SELECT COUNT(*) FROM sales;").fetchone()[0]

        return {
            "db_path": str(Path(db_path).resolve()),
            "table_name": "sales",
            "rows_inserted": int(row_count),
            "columns_count": len(cols),
        }
    except sqlite3.Error as exc:
        raise RetailDatabaseError(f"Failed to persist retail data to SQLite: {exc}") from exc


def run_parameterized_query(
    query: str,
    params: tuple[Any, ...] | list[Any] = (),
    db_path: str | Path = DEFAULT_DB_PATH,
) -> pd.DataFrame:
    """
    Execute a read-only parameterized SELECT query against the SQLite database
    and return a pandas DataFrame. Blocks mutating SQL statements.
    """
    stripped = query.strip().lstrip(";").strip()
    upper = stripped.upper()
    if not (upper.startswith("SELECT") or upper.startswith("WITH")):
        raise RetailDatabaseError("Only read-only SELECT / WITH queries are permitted.")

    forbidden_keywords = ("DROP ", "DELETE ", "UPDATE ", "INSERT ", "ALTER ", "ATTACH ", "DETACH ", "PRAGMA ", "REPLACE ")
    for kw in forbidden_keywords:
        if kw in upper:
            raise RetailDatabaseError(f"Disallowed SQL keyword detected in read-only query: {kw.strip()}")

    try:
        with get_connection(db_path) as conn:
            return pd.read_sql_query(stripped, conn, params=tuple(params))
    except sqlite3.Error as exc:
        raise RetailDatabaseError(f"SQL query execution failed: {exc}") from exc


def database_has_sales_data(db_path: str | Path = DEFAULT_DB_PATH) -> bool:
    """Return True if the SQLite database exists and `sales` has at least 1 row."""
    path = Path(db_path)
    if not path.exists():
        return False
    try:
        with get_connection(path) as conn:
            cur = conn.cursor()
            cur.execute("SELECT name FROM sqlite_master WHERE type='table' AND name='sales';")
            if cur.fetchone() is None:
                return False
            count = cur.execute("SELECT COUNT(*) FROM sales;").fetchone()[0]
            return int(count) > 0
    except RetailDatabaseError:
        return False


def get_database_summary(db_path: str | Path = DEFAULT_DB_PATH) -> dict[str, Any]:
    """Return table metadata and row count for display in the UI."""
    if not database_has_sales_data(db_path):
        return {"exists": False, "rows": 0, "columns": [], "db_path": str(Path(db_path).resolve())}
    with get_connection(db_path) as conn:
        cur = conn.cursor()
        row_count = int(cur.execute("SELECT COUNT(*) FROM sales;").fetchone()[0])
        col_info = cur.execute("PRAGMA table_info(sales);").fetchall()
        columns = [{"name": row["name"], "type": row["type"]} for row in col_info]
    return {
        "exists": True,
        "rows": row_count,
        "columns": columns,
        "db_path": str(Path(db_path).resolve()),
    }
