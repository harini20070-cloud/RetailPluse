"""
RetailPulse - Automated Business Intelligence & Insights Engine.

Dynamically analyzes cleaned retail sales DataFrames to surface calculated
findings and separate, actionable business recommendations. No metrics are
hardcoded; all numbers, trends, anomalies, and recommendations derive directly
from the active dataset.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any

import numpy as np
import pandas as pd


@dataclass
class InsightItem:
    """Single business intelligence finding paired with a concrete action."""

    category_tag: str
    title: str
    severity: str  # "positive", "warning", "critical", "info"
    calculated_finding: str
    suggested_action: str
    supporting_metric: str


@dataclass
class InsightsReport:
    """Complete dynamic BI report generated from the active dataset."""

    summary_kpis: dict[str, Any] = field(default_factory=dict)
    insights: list[InsightItem] = field(default_factory=list)
    monthly_growth_df: pd.DataFrame = field(default_factory=pd.DataFrame)
    unusual_months_df: pd.DataFrame = field(default_factory=pd.DataFrame)
    loss_products_df: pd.DataFrame = field(default_factory=pd.DataFrame)


def generate_business_insights(df: pd.DataFrame) -> InsightsReport:
    """
    Compute dynamic business intelligence findings and recommendations from a
    cleaned retail DataFrame.
    """
    if df is None or df.empty:
        return InsightsReport()

    work = df.copy()
    work["Order Date"] = pd.to_datetime(work["Order Date"], errors="coerce")
    work = work.dropna(subset=["Order Date"])
    if work.empty:
        return InsightsReport()

    if "Order Month" not in work.columns:
        work["Order Month"] = work["Order Date"].dt.strftime("%Y-%m")

    total_revenue = float(work["Sales"].sum())
    total_profit = float(work["Profit"].sum())
    total_orders = int(work["Order ID"].nunique())
    overall_margin = (total_profit / total_revenue * 100.0) if total_revenue > 0 else 0.0
    avg_order_value = (total_revenue / total_orders) if total_orders > 0 else 0.0

    insights: list[InsightItem] = []

    # 1. Highest Revenue-Generating Region & Lowest-Performing Region
    region_grp = (
        work.groupby("Region", as_index=False)
        .agg(
            Revenue=("Sales", "sum"),
            Profit=("Profit", "sum"),
            Orders=("Order ID", "nunique"),
            Avg_Discount=("Discount", "mean"),
        )
        .sort_values("Revenue", ascending=False)
    )
    if not region_grp.empty:
        top_reg = region_grp.iloc[0]
        top_share = (top_reg["Revenue"] / total_revenue * 100.0) if total_revenue > 0 else 0.0
        top_margin = (top_reg["Profit"] / top_reg["Revenue"] * 100.0) if top_reg["Revenue"] > 0 else 0.0

        insights.append(
            InsightItem(
                category_tag="Regional Leadership",
                title=f"Highest Revenue Region: {top_reg['Region']}",
                severity="positive",
                calculated_finding=(
                    f"{top_reg['Region']} generated ${top_reg['Revenue']:,.2f} in sales "
                    f"({top_share:.1f}% of total revenue) across {int(top_reg['Orders']):,} orders, "
                    f"delivering ${top_reg['Profit']:,.2f} profit ({top_margin:.1f}% margin)."
                ),
                suggested_action=(
                    f"Prioritize inventory availability and fulfillment capacity in {top_reg['Region']} during peak months, "
                    f"and replicate its top-converting product mix and pricing discipline across slower territories."
                ),
                supporting_metric=f"${top_reg['Revenue']:,.0f} ({top_share:.1f}% share)",
            )
        )

        if len(region_grp) > 1:
            low_reg_rev = region_grp.sort_values("Revenue", ascending=True).iloc[0]
            low_reg_prof = region_grp.sort_values("Profit", ascending=True).iloc[0]
            low_share = (low_reg_rev["Revenue"] / total_revenue * 100.0) if total_revenue > 0 else 0.0
            low_margin = (low_reg_prof["Profit"] / low_reg_prof["Revenue"] * 100.0) if low_reg_prof["Revenue"] > 0 else 0.0

            insights.append(
                InsightItem(
                    category_tag="Regional Gap",
                    title=f"Lowest-Performing Region: {low_reg_rev['Region']}",
                    severity="warning" if low_reg_prof["Profit"] >= 0 else "critical",
                    calculated_finding=(
                        f"{low_reg_rev['Region']} recorded the lowest revenue at ${low_reg_rev['Revenue']:,.2f} "
                        f"({low_share:.1f}% share, {int(low_reg_rev['Orders']):,} orders). "
                        f"By profit, {low_reg_prof['Region']} is lowest at ${low_reg_prof['Profit']:,.2f} "
                        f"({low_margin:.1f}% margin, avg discount {low_reg_prof['Avg_Discount'] * 100:.1f}%)."
                    ),
                    suggested_action=(
                        f"Audit customer acquisition channels and regional shipping costs in {low_reg_rev['Region']}; "
                        f"run targeted B2B/Corporate outreach and cap excessive discounting in {low_reg_prof['Region']}."
                    ),
                    supporting_metric=f"${low_reg_rev['Revenue']:,.0f} rev | {low_margin:.1f}% margin",
                )
            )

    # 2. Most Profitable Category
    cat_grp = (
        work.groupby("Category", as_index=False)
        .agg(Revenue=("Sales", "sum"), Profit=("Profit", "sum"), Orders=("Order ID", "nunique"))
        .sort_values("Profit", ascending=False)
    )
    if not cat_grp.empty:
        best_cat = cat_grp.iloc[0]
        cat_margin = (best_cat["Profit"] / best_cat["Revenue"] * 100.0) if best_cat["Revenue"] > 0 else 0.0
        profit_share = (best_cat["Profit"] / total_profit * 100.0) if total_profit != 0 else 0.0
        weakest_cat = cat_grp.iloc[-1]
        weak_margin = (weakest_cat["Profit"] / weakest_cat["Revenue"] * 100.0) if weakest_cat["Revenue"] > 0 else 0.0

        insights.append(
            InsightItem(
                category_tag="Category Profitability",
                title=f"Most Profitable Category: {best_cat['Category']}",
                severity="positive",
                calculated_finding=(
                    f"{best_cat['Category']} produced ${best_cat['Profit']:,.2f} in net profit "
                    f"({cat_margin:.1f}% margin on ${best_cat['Revenue']:,.2f} sales, {profit_share:.1f}% of total profit). "
                    + (
                        f"By contrast, {weakest_cat['Category']} achieved ${weakest_cat['Profit']:,.2f} profit ({weak_margin:.1f}% margin)."
                        if len(cat_grp) > 1
                        else ""
                    )
                ),
                suggested_action=(
                    f"Bundle high-margin {best_cat['Category']} items with slower-margin {weakest_cat['Category']} orders "
                    f"to lift overall basket margin without relying on blanket price cuts."
                ),
                supporting_metric=f"${best_cat['Profit']:,.0f} ({cat_margin:.1f}% margin)",
            )
        )

    # 3. Best-Selling Products
    prod_grp = (
        work.groupby(["Product Name", "Category"], as_index=False)
        .agg(
            Revenue=("Sales", "sum"),
            Profit=("Profit", "sum"),
            Units=("Quantity", "sum"),
            Avg_Discount=("Discount", "mean"),
        )
    )
    if not prod_grp.empty:
        top_rev_prod = prod_grp.sort_values("Revenue", ascending=False).iloc[0]
        top_unit_prod = prod_grp.sort_values("Units", ascending=False).iloc[0]
        prod_margin = (top_rev_prod["Profit"] / top_rev_prod["Revenue"] * 100.0) if top_rev_prod["Revenue"] > 0 else 0.0

        insights.append(
            InsightItem(
                category_tag="Product Winners",
                title=f"Top Revenue Product: {top_rev_prod['Product Name'][:48]}",
                severity="positive",
                calculated_finding=(
                    f"'{top_rev_prod['Product Name']}' ({top_rev_prod['Category']}) led revenue at "
                    f"${top_rev_prod['Revenue']:,.2f} across {int(top_rev_prod['Units']):,} units "
                    f"(${top_rev_prod['Profit']:,.2f} profit, {prod_margin:.1f}% margin). "
                    f"Highest unit volume was '{top_unit_prod['Product Name']}' with {int(top_unit_prod['Units']):,} units sold."
                ),
                suggested_action=(
                    "Protect safety stock levels for top-revenue and top-volume SKUs, negotiate volume supplier rebates, "
                    "and feature them in cross-sell recommendations on checkout."
                ),
                supporting_metric=f"${top_rev_prod['Revenue']:,.0f} | {int(top_rev_prod['Units']):,} units",
            )
        )

    # 4. Loss-Making Products
    loss_prods = prod_grp[prod_grp["Profit"] < 0].sort_values("Profit", ascending=True).copy()
    if not loss_prods.empty:
        total_loss_val = float(loss_prods["Profit"].sum())
        worst_prod = loss_prods.iloc[0]
        avg_disc_loss = float(loss_prods["Avg_Discount"].mean() * 100.0)
        profitable_prods = prod_grp[prod_grp["Profit"] >= 0]
        avg_disc_prof = float(profitable_prods["Avg_Discount"].mean() * 100.0) if not profitable_prods.empty else 0.0

        insights.append(
            InsightItem(
                category_tag="Margin Leakage",
                title=f"{len(loss_prods)} Loss-Making Product(s) Detected",
                severity="critical",
                calculated_finding=(
                    f"{len(loss_prods)} distinct product(s) generated a combined net loss of ${abs(total_loss_val):,.2f}. "
                    f"Worst performer: '{worst_prod['Product Name']}' (${worst_prod['Profit']:,.2f} loss on "
                    f"${worst_prod['Revenue']:,.2f} sales at {worst_prod['Avg_Discount'] * 100:.1f}% avg discount). "
                    f"Loss-making SKUs averaged {avg_disc_loss:.1f}% discount vs. {avg_disc_prof:.1f}% on profitable SKUs."
                ),
                suggested_action=(
                    "Set hard approval caps on discounts above 20% for low-margin sub-categories, renegotiate vendor cost "
                    "on the bottom 10 SKUs, or discontinue chronically unprofitable items with low attach rates."
                ),
                supporting_metric=f"-${abs(total_loss_val):,.0f} across {len(loss_prods)} SKUs",
            )
        )
    else:
        insights.append(
            InsightItem(
                category_tag="Margin Health",
                title="Zero Loss-Making Products in Current Scope",
                severity="positive",
                calculated_finding="All products in the current selection generated non-negative cumulative profit.",
                suggested_action="Maintain current pricing guardrails and monitor high-discount orders proactively.",
                supporting_metric="0 unprofitable SKUs",
            )
        )

    # 5. Monthly Sales Growth
    monthly = (
        work.groupby("Order Month", as_index=False)
        .agg(Revenue=("Sales", "sum"), Profit=("Profit", "sum"), Orders=("Order ID", "nunique"))
        .sort_values("Order Month")
        .reset_index(drop=True)
    )
    monthly["MoM Growth (%)"] = monthly["Revenue"].pct_change() * 100.0

    if len(monthly) >= 2:
        valid_mom = monthly["MoM Growth (%)"].dropna()
        avg_mom = float(valid_mom.mean()) if not valid_mom.empty else 0.0
        latest_row = monthly.iloc[-1]
        prev_row = monthly.iloc[-2]
        latest_mom = float(latest_row["MoM Growth (%)"]) if pd.notna(latest_row["MoM Growth (%)"]) else 0.0
        peak_month = monthly.sort_values("Revenue", ascending=False).iloc[0]
        trough_month = monthly.sort_values("Revenue", ascending=True).iloc[0]

        insights.append(
            InsightItem(
                category_tag="Growth Trajectory",
                title=f"Monthly Sales Growth: {latest_mom:+.1f}% Latest MoM",
                severity="positive" if latest_mom >= 0 else "warning",
                calculated_finding=(
                    f"Across {len(monthly)} month(s), average MoM revenue growth was {avg_mom:+.1f}%. "
                    f"Latest month ({latest_row['Order Month']}) recorded ${latest_row['Revenue']:,.2f} vs. "
                    f"${prev_row['Revenue']:,.2f} in {prev_row['Order Month']} ({latest_mom:+.1f}%). "
                    f"Peak month was {peak_month['Order Month']} (${peak_month['Revenue']:,.2f}); "
                    f"lowest was {trough_month['Order Month']} (${trough_month['Revenue']:,.2f})."
                ),
                suggested_action=(
                    f"Plan promotional campaigns and warehouse staffing 4-6 weeks ahead of historical peak ({peak_month['Order Month']}), "
                    f"and launch retention incentives during historically softer months like {trough_month['Order Month']}."
                ),
                supporting_metric=f"{avg_mom:+.1f}% avg MoM",
            )
        )

    # 6. Unusual Sales Patterns (Statistical Z-score & Discount Anomaly)
    unusual_months_df = pd.DataFrame()
    if len(monthly) >= 4:
        rev_mean = float(monthly["Revenue"].mean())
        rev_std = float(monthly["Revenue"].std(ddof=0))
        if rev_std > 0:
            monthly["Z-Score"] = (monthly["Revenue"] - rev_mean) / rev_std
            unusual_months_df = monthly[monthly["Z-Score"].abs() >= 1.5].copy()

    # Also check heavy discount orders (>25% discount) impact on profit
    heavy_disc = work[work["Discount"] > 0.25]
    normal_disc = work[work["Discount"] <= 0.25]
    heavy_disc_margin = (
        (heavy_disc["Profit"].sum() / heavy_disc["Sales"].sum() * 100.0)
        if not heavy_disc.empty and heavy_disc["Sales"].sum() > 0
        else None
    )
    normal_disc_margin = (
        (normal_disc["Profit"].sum() / normal_disc["Sales"].sum() * 100.0)
        if not normal_disc.empty and normal_disc["Sales"].sum() > 0
        else None
    )

    pattern_parts: list[str] = []
    if not unusual_months_df.empty:
        descs = [
            f"{r['Order Month']} (${r['Revenue']:,.0f}, z={r['Z-Score']:+.2f})"
            for _, r in unusual_months_df.iterrows()
        ]
        pattern_parts.append(f"Statistical monthly revenue outliers (|z| >= 1.5): {', '.join(descs[:4])}.")
    else:
        pattern_parts.append("No extreme monthly revenue spikes/drops exceeded |z| >= 1.5.")

    if heavy_disc_margin is not None and normal_disc_margin is not None:
        pattern_parts.append(
            f"Orders with >25% discount ({len(heavy_disc):,} line items) yielded a {heavy_disc_margin:.1f}% margin "
            f"compared to {normal_disc_margin:.1f}% for <=25% discount orders."
        )

    # Check high-value single-order outlier via IQR
    order_vals = work.groupby("Order ID")["Sales"].sum()
    if len(order_vals) >= 4:
        q1, q3 = order_vals.quantile(0.25), order_vals.quantile(0.75)
        iqr = q3 - q1
        upper_fence = q3 + 1.5 * iqr
        outlier_orders = order_vals[order_vals > upper_fence]
        if not outlier_orders.empty:
            pattern_parts.append(
                f"{len(outlier_orders):,} high-value outlier order(s) exceeded the IQR upper fence (${upper_fence:,.2f}), "
                f"peaking at ${outlier_orders.max():,.2f}."
            )

    insights.append(
        InsightItem(
            category_tag="Anomaly & Pattern Detection",
            title="Unusual Sales & Discount Patterns",
            severity="info" if (heavy_disc_margin is None or heavy_disc_margin >= 0) else "warning",
            calculated_finding=" ".join(pattern_parts),
            suggested_action=(
                "Investigate outlier months for seasonal surges or bulk B2B contracts to separate repeatable demand from one-off deals, "
                "and enforce margin-floor approval workflows whenever discounts exceed 20%."
            ),
            supporting_metric=f"{len(unusual_months_df)} outlier month(s)" if not unusual_months_df.empty else "Pattern scan complete",
        )
    )

    summary_kpis = {
        "total_revenue": total_revenue,
        "total_profit": total_profit,
        "total_orders": total_orders,
        "overall_margin": overall_margin,
        "avg_order_value": avg_order_value,
        "loss_making_products_count": int(len(loss_prods)),
    }

    return InsightsReport(
        summary_kpis=summary_kpis,
        insights=insights,
        monthly_growth_df=monthly,
        unusual_months_df=unusual_months_df,
        loss_products_df=loss_prods,
    )
