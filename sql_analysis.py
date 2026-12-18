"""
RetailPulse - SQL Analytics Module.

Implements all 15 required retail analytics SQL queries against SQLite using
parameterized filters to prevent SQL injection, returning structured DataFrames
along with the exact SQL executed.
"""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import Any

import pandas as pd

from database import DEFAULT_DB_PATH, RetailDatabaseError, run_parameterized_query


@dataclass
class SQLQuerySpec:
    """Definition of an analytical SQL query."""

    key: str
    number: int
    title: str
    description: str
    sql_template: str


@dataclass
class SQLQueryResult:
    """Execution result of an analytical SQL query."""

    spec: SQLQuerySpec
    sql_displayed: str
    df: pd.DataFrame
    error: str | None = None


def _build_where_clause(
    start_date: str | None = None,
    end_date: str | None = None,
    regions: list[str] | None = None,
    categories: list[str] | None = None,
    segments: list[str] | None = None,
) -> tuple[str, list[Any]]:
    """
    Construct a safe parameterized WHERE clause using `?` placeholders.
    Never interpolates user values directly into SQL text.
    """
    clauses: list[str] = []
    params: list[Any] = []

    if start_date:
        clauses.append("order_date >= ?")
        params.append(start_date)
    if end_date:
        clauses.append("order_date <= ?")
        params.append(end_date)
    if regions:
        placeholders = ", ".join(["?"] * len(regions))
        clauses.append(f"region IN ({placeholders})")
        params.extend(regions)
    if categories:
        placeholders = ", ".join(["?"] * len(categories))
        clauses.append(f"category IN ({placeholders})")
        params.extend(categories)
    if segments:
        placeholders = ", ".join(["?"] * len(segments))
        clauses.append(f"segment IN ({placeholders})")
        params.extend(segments)

    if not clauses:
        return "", params
    return "WHERE " + " AND ".join(clauses), params


ANALYTICS_QUERIES: list[SQLQuerySpec] = [
    SQLQuerySpec(
        key="total_revenue",
        number=1,
        title="1. Total Revenue",
        description="Calculates total gross sales revenue, units sold, and line items.",
        sql_template="""SELECT
    ROUND(SUM(sales), 2) AS total_revenue,
    SUM(quantity) AS total_units_sold,
    COUNT(*) AS line_items
FROM sales
{WHERE_CLAUSE};""",
    ),
    SQLQuerySpec(
        key="total_profit",
        number=2,
        title="2. Total Profit",
        description="Calculates total net profit and overall profit margin percentage.",
        sql_template="""SELECT
    ROUND(SUM(profit), 2) AS total_profit,
    ROUND(SUM(sales), 2) AS total_revenue,
    ROUND(CASE WHEN SUM(sales) > 0 THEN (SUM(profit) * 100.0 / SUM(sales)) ELSE 0 END, 2) AS profit_margin_pct
FROM sales
{WHERE_CLAUSE};""",
    ),
    SQLQuerySpec(
        key="total_orders",
        number=3,
        title="3. Total Orders",
        description="Counts distinct orders, distinct customers, and average items per order.",
        sql_template="""SELECT
    COUNT(DISTINCT order_id) AS total_orders,
    COUNT(DISTINCT customer_id) AS unique_customers,
    ROUND(CAST(COUNT(*) AS REAL) / NULLIF(COUNT(DISTINCT order_id), 0), 2) AS avg_items_per_order
FROM sales
{WHERE_CLAUSE};""",
    ),
    SQLQuerySpec(
        key="average_order_value",
        number=4,
        title="4. Average Order Value (AOV)",
        description="Computes average revenue and profit per distinct order.",
        sql_template="""WITH order_totals AS (
    SELECT
        order_id,
        SUM(sales) AS order_revenue,
        SUM(profit) AS order_profit
    FROM sales
    {WHERE_CLAUSE}
    GROUP BY order_id
)
SELECT
    COUNT(*) AS total_orders,
    ROUND(AVG(order_revenue), 2) AS average_order_value,
    ROUND(AVG(order_profit), 2) AS average_order_profit,
    ROUND(MAX(order_revenue), 2) AS largest_order_value
FROM order_totals;""",
    ),
    SQLQuerySpec(
        key="monthly_revenue_trends",
        number=5,
        title="5. Monthly Revenue Trends",
        description="Tracks monthly revenue, profit, margin %, and order count chronologically.",
        sql_template="""SELECT
    order_month,
    COUNT(DISTINCT order_id) AS orders,
    ROUND(SUM(sales), 2) AS revenue,
    ROUND(SUM(profit), 2) AS profit,
    ROUND(CASE WHEN SUM(sales) > 0 THEN (SUM(profit) * 100.0 / SUM(sales)) ELSE 0 END, 2) AS profit_margin_pct
FROM sales
{WHERE_CLAUSE}
GROUP BY order_month
ORDER BY order_month ASC;""",
    ),
    SQLQuerySpec(
        key="yearly_sales_trends",
        number=6,
        title="6. Yearly Sales Trends",
        description="Summarizes annual revenue, profit, units sold, and distinct orders.",
        sql_template="""SELECT
    order_year,
    COUNT(DISTINCT order_id) AS total_orders,
    SUM(quantity) AS units_sold,
    ROUND(SUM(sales), 2) AS total_revenue,
    ROUND(SUM(profit), 2) AS total_profit,
    ROUND(CASE WHEN SUM(sales) > 0 THEN (SUM(profit) * 100.0 / SUM(sales)) ELSE 0 END, 2) AS profit_margin_pct
FROM sales
{WHERE_CLAUSE}
GROUP BY order_year
ORDER BY order_year ASC;""",
    ),
    SQLQuerySpec(
        key="top_10_products",
        number=7,
        title="7. Top 10 Best-Selling Products",
        description="Ranks the top 10 products by total sales revenue.",
        sql_template="""SELECT
    product_name,
    category,
    sub_category,
    SUM(quantity) AS units_sold,
    ROUND(SUM(sales), 2) AS total_revenue,
    ROUND(SUM(profit), 2) AS total_profit,
    ROUND(CASE WHEN SUM(sales) > 0 THEN (SUM(profit) * 100.0 / SUM(sales)) ELSE 0 END, 2) AS profit_margin_pct
FROM sales
{WHERE_CLAUSE}
GROUP BY product_name, category, sub_category
ORDER BY total_revenue DESC
LIMIT 10;""",
    ),
    SQLQuerySpec(
        key="bottom_10_products",
        number=8,
        title="8. Bottom 10 Performing Products",
        description="Identifies the 10 lowest-profit products requiring pricing or cost review.",
        sql_template="""SELECT
    product_name,
    category,
    sub_category,
    SUM(quantity) AS units_sold,
    ROUND(SUM(sales), 2) AS total_revenue,
    ROUND(SUM(profit), 2) AS total_profit,
    ROUND(AVG(discount) * 100, 1) AS avg_discount_pct
FROM sales
{WHERE_CLAUSE}
GROUP BY product_name, category, sub_category
ORDER BY total_profit ASC, total_revenue ASC
LIMIT 10;""",
    ),
    SQLQuerySpec(
        key="region_wise_revenue",
        number=9,
        title="9. Region-Wise Revenue",
        description="Compares revenue, order volume, and revenue share across geographic regions.",
        sql_template="""SELECT
    region,
    COUNT(DISTINCT order_id) AS total_orders,
    SUM(quantity) AS units_sold,
    ROUND(SUM(sales), 2) AS total_revenue,
    ROUND(SUM(sales) * 100.0 / NULLIF((SELECT SUM(sales) FROM sales {WHERE_CLAUSE}), 0), 2) AS revenue_share_pct
FROM sales
{WHERE_CLAUSE}
GROUP BY region
ORDER BY total_revenue DESC;""",
    ),
    SQLQuerySpec(
        key="category_wise_revenue",
        number=10,
        title="10. Category-Wise Revenue",
        description="Evaluates revenue, profit, and margin contribution by product category.",
        sql_template="""SELECT
    category,
    COUNT(DISTINCT order_id) AS total_orders,
    SUM(quantity) AS units_sold,
    ROUND(SUM(sales), 2) AS total_revenue,
    ROUND(SUM(profit), 2) AS total_profit,
    ROUND(CASE WHEN SUM(sales) > 0 THEN (SUM(profit) * 100.0 / SUM(sales)) ELSE 0 END, 2) AS profit_margin_pct
FROM sales
{WHERE_CLAUSE}
GROUP BY category
ORDER BY total_revenue DESC;""",
    ),
    SQLQuerySpec(
        key="subcategory_performance",
        number=11,
        title="11. Sub-Category Performance",
        description="Breaks down revenue, profit, average discount, and margin across all sub-categories.",
        sql_template="""SELECT
    category,
    sub_category,
    COUNT(DISTINCT order_id) AS orders,
    SUM(quantity) AS units_sold,
    ROUND(SUM(sales), 2) AS total_revenue,
    ROUND(SUM(profit), 2) AS total_profit,
    ROUND(AVG(discount) * 100, 1) AS avg_discount_pct,
    ROUND(CASE WHEN SUM(sales) > 0 THEN (SUM(profit) * 100.0 / SUM(sales)) ELSE 0 END, 2) AS profit_margin_pct
FROM sales
{WHERE_CLAUSE}
GROUP BY category, sub_category
ORDER BY total_revenue DESC;""",
    ),
    SQLQuerySpec(
        key="profit_by_region",
        number=12,
        title="12. Profit by Region",
        description="Compares regional profitability, average discount, and profit margin.",
        sql_template="""SELECT
    region,
    ROUND(SUM(sales), 2) AS total_revenue,
    ROUND(SUM(profit), 2) AS total_profit,
    ROUND(CASE WHEN SUM(sales) > 0 THEN (SUM(profit) * 100.0 / SUM(sales)) ELSE 0 END, 2) AS profit_margin_pct,
    ROUND(AVG(discount) * 100, 1) AS avg_discount_pct
FROM sales
{WHERE_CLAUSE}
GROUP BY region
ORDER BY total_profit DESC;""",
    ),
    SQLQuerySpec(
        key="loss_making_products",
        number=13,
        title="13. Loss-Making Products",
        description="Lists all products generating net negative profit (total_profit < 0).",
        sql_template="""SELECT
    product_name,
    category,
    sub_category,
    COUNT(DISTINCT order_id) AS orders,
    SUM(quantity) AS units_sold,
    ROUND(SUM(sales), 2) AS total_revenue,
    ROUND(SUM(profit), 2) AS net_loss,
    ROUND(AVG(discount) * 100, 1) AS avg_discount_pct
FROM sales
{WHERE_CLAUSE}
GROUP BY product_name, category, sub_category
HAVING SUM(profit) < 0
ORDER BY net_loss ASC;""",
    ),
    SQLQuerySpec(
        key="customer_segment_analysis",
        number=14,
        title="14. Customer Segment Analysis",
        description="Analyzes orders, customers, revenue, profit, and AOV per customer segment.",
        sql_template="""SELECT
    segment,
    COUNT(DISTINCT customer_id) AS unique_customers,
    COUNT(DISTINCT order_id) AS total_orders,
    ROUND(SUM(sales), 2) AS total_revenue,
    ROUND(SUM(profit), 2) AS total_profit,
    ROUND(SUM(sales) / NULLIF(COUNT(DISTINCT order_id), 0), 2) AS avg_order_value,
    ROUND(CASE WHEN SUM(sales) > 0 THEN (SUM(profit) * 100.0 / SUM(sales)) ELSE 0 END, 2) AS profit_margin_pct
FROM sales
{WHERE_CLAUSE}
GROUP BY segment
ORDER BY total_revenue DESC;""",
    ),
    SQLQuerySpec(
        key="discount_vs_profit",
        number=15,
        title="15. Discount vs Profit Analysis",
        description="Groups transactions into discount tiers to quantify margin erosion from discounting.",
        sql_template="""SELECT
    CASE
        WHEN discount = 0 THEN '0% (No Discount)'
        WHEN discount <= 0.10 THEN '1% - 10%'
        WHEN discount <= 0.20 THEN '11% - 20%'
        WHEN discount <= 0.30 THEN '21% - 30%'
        ELSE '> 30% (Heavy Discount)'
    END AS discount_tier,
    COUNT(*) AS line_items,
    ROUND(SUM(sales), 2) AS total_revenue,
    ROUND(SUM(profit), 2) AS total_profit,
    ROUND(AVG(profit), 2) AS avg_profit_per_item,
    ROUND(CASE WHEN SUM(sales) > 0 THEN (SUM(profit) * 100.0 / SUM(sales)) ELSE 0 END, 2) AS profit_margin_pct
FROM sales
{WHERE_CLAUSE}
GROUP BY discount_tier
ORDER BY MIN(discount) ASC;""",
    ),
]


def execute_analysis_query(
    spec: SQLQuerySpec,
    db_path: str | Path = DEFAULT_DB_PATH,
    start_date: str | None = None,
    end_date: str | None = None,
    regions: list[str] | None = None,
    categories: list[str] | None = None,
    segments: list[str] | None = None,
) -> SQLQueryResult:
    """Execute one of the 15 analytical SQL queries safely with optional filters."""
    where_clause, base_params = _build_where_clause(
        start_date=start_date,
        end_date=end_date,
        regions=regions,
        categories=categories,
        segments=segments,
    )
    # Count how many times {WHERE_CLAUSE} appears (e.g., region_wise_revenue uses it twice)
    occurrences = spec.sql_template.count("{WHERE_CLAUSE}")
    params = base_params * occurrences
    sql = spec.sql_template.replace("{WHERE_CLAUSE}", where_clause).replace("\n\n;", "\n;")

    try:
        df = run_parameterized_query(sql, params=params, db_path=db_path)
        return SQLQueryResult(spec=spec, sql_displayed=sql, df=df)
    except RetailDatabaseError as exc:
        return SQLQueryResult(spec=spec, sql_displayed=sql, df=pd.DataFrame(), error=str(exc))


def run_all_analysis_queries(
    db_path: str | Path = DEFAULT_DB_PATH,
    start_date: str | None = None,
    end_date: str | None = None,
    regions: list[str] | None = None,
    categories: list[str] | None = None,
    segments: list[str] | None = None,
) -> dict[str, SQLQueryResult]:
    """Execute all 15 SQL queries and return a dictionary keyed by `spec.key`."""
    results: dict[str, SQLQueryResult] = {}
    for spec in ANALYTICS_QUERIES:
        results[spec.key] = execute_analysis_query(
            spec=spec,
            db_path=db_path,
            start_date=start_date,
            end_date=end_date,
            regions=regions,
            categories=categories,
            segments=segments,
        )
    return results
