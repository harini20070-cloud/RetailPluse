"""
RetailPulse - Sample Superstore Dataset Generator.

Generates a realistic retail sales CSV (`data/raw/sample_superstore_dirty.csv`)
with ~1,200+ transactions across 2023-2025, including intentional real-world
data quality defects (duplicates, missing values, mixed date formats, currency
strings, invalid quantities, out-of-range discounts) to demonstrate RetailPulse's
data profiling and transparent cleaning pipeline.
"""

from __future__ import annotations

from pathlib import Path
import random
from datetime import datetime, timedelta

import numpy as np
import pandas as pd


PRODUCTS = [
    # (Product ID, Category, Sub-Category, Product Name, Base Price, Base Margin)
    ("TEC-PH-1001", "Technology", "Phones", "Apple iPhone 15 Pro Max 256GB", 1199.0, 0.24),
    ("TEC-PH-1002", "Technology", "Phones", "Samsung Galaxy S24 Ultra", 1099.0, 0.22),
    ("TEC-PH-1003", "Technology", "Phones", "Google Pixel 9 Pro", 949.0, 0.21),
    ("TEC-CO-1004", "Technology", "Copiers", "Canon imageCLASS MF753Cdw Laser Copier", 649.0, 0.32),
    ("TEC-CO-1005", "Technology", "Copiers", "HP LaserJet Enterprise MFP", 899.0, 0.30),
    ("TEC-AC-1006", "Technology", "Accessories", "Logitech MX Master 3S Mouse", 99.0, 0.38),
    ("TEC-AC-1007", "Technology", "Accessories", "Anker 100W USB-C GaN Hub", 79.0, 0.40),
    ("TEC-MA-1008", "Technology", "Machines", "3Doodler Pro Printing Pen", 249.0, -0.05),
    ("FUR-CH-2001", "Furniture", "Chairs", "Herman Miller Aeron Ergonomic Chair", 1250.0, 0.18),
    ("FUR-CH-2002", "Furniture", "Chairs", "Hon Ignition 2.0 Mesh Task Chair", 385.0, 0.14),
    ("FUR-TA-2003", "Furniture", "Tables", "Bretford Rectangular Conference Table", 720.0, -0.08),
    ("FUR-TA-2004", "Furniture", "Tables", "Chromcraft Bullnose Wood Dining Table", 540.0, -0.06),
    ("FUR-BO-2005", "Furniture", "Bookcases", "Bush Heritage 5-Shelf Bookcase", 295.0, 0.04),
    ("FUR-FU-2006", "Furniture", "Furnishings", "Eldon Executive Desk Organizer", 48.0, 0.28),
    ("OFF-BI-3001", "Office Supplies", "Binders", "Fellowes PB500 Binding Machine", 340.0, 0.26),
    ("OFF-BI-3002", "Office Supplies", "Binders", "Avery Heavy-Duty View Binder 12-Pack", 64.0, 0.34),
    ("OFF-ST-3003", "Office Supplies", "Storage", "Fellowes Bankers Box 20-Pack", 88.0, 0.22),
    ("OFF-PA-3004", "Office Supplies", "Paper", "Hammermill Premium Copy Paper 10-Ream", 58.0, 0.36),
    ("OFF-AP-3005", "Office Supplies", "Appliances", "Keurig K-Elite Commercial Brewer", 189.0, 0.27),
    ("OFF-SU-3006", "Office Supplies", "Supplies", "Martin Yale Automatic Letter Opener", 415.0, -0.04),
    ("OFF-AR-3007", "Office Supplies", "Art", "Prismacolor Premier Studio Set 72pc", 74.0, 0.31),
    ("OFF-EN-3008", "Office Supplies", "Envelopes", "Quality Park Security Envelopes 500ct", 36.0, 0.35),
]

REGIONS = {
    "West": [("California", "Los Angeles"), ("California", "San Francisco"), ("Washington", "Seattle"), ("Colorado", "Denver")],
    "East": [("New York", "New York City"), ("Massachusetts", "Boston"), ("Pennsylvania", "Philadelphia"), ("New Jersey", "Newark")],
    "Central": [("Illinois", "Chicago"), ("Texas", "Houston"), ("Texas", "Dallas"), ("Michigan", "Detroit")],
    "South": [("Florida", "Miami"), ("Georgia", "Atlanta"), ("North Carolina", "Charlotte"), ("Tennessee", "Nashville")],
}

REGION_WEIGHTS = [0.34, 0.30, 0.21, 0.15]
SEGMENTS = ["Consumer", "Corporate", "Home Office"]
SEGMENT_WEIGHTS = [0.50, 0.32, 0.18]

CUSTOMERS = [
    (f"CG-{1000 + i}", f"{fn} {ln}")
    for i, (fn, ln) in enumerate(
        [
            ("Aarav", "Sharma"), ("Claire", "Gute"), ("Darrin", "Van Huff"), ("Sean", "O'Donnell"),
            ("Brosina", "Hoffman"), ("Andrew", "Allen"), ("Irene", "Maddox"), ("Harold", "Pawlan"),
            ("Pete", "Kriz"), ("Alejandro", "Grove"), ("Zuschuss", "Donnell"), ("Ken", "Black"),
            ("Sandra", "Flanagan"), ("Emily", "Burns"), ("Eric", "Hoffmann"), ("Tracy", "Blumstein"),
            ("Matt", "Abelman"), ("Gene", "Hale"), ("Steve", "Nguyen"), ("Linda", "Cazamias"),
            ("Priya", "Nair"), ("Rohan", "Mehta"), ("Elena", "Rostova"), ("Marcus", "Vance"),
            ("Nadia", "Kowalski"), ("Daniel", "Brooks"), ("Sophia", "Chen"), ("Liam", "Patel"),
        ]
    )
]


def generate_sample_superstore_csv(output_path: str | Path, seed: int = 42, n_orders: int = 850) -> Path:
    """Create a realistic Superstore-style CSV with intentional dirty anomalies."""
    rng = random.Random(seed)
    np_rng = np.random.default_rng(seed)

    start_date = datetime(2023, 1, 1)
    end_date = datetime(2025, 11, 30)
    total_days = (end_date - start_date).days

    rows: list[dict[str, object]] = []
    region_names = list(REGIONS.keys())

    for order_idx in range(1, n_orders + 1):
        # Introduce seasonal Q4 (Nov-Dec) uplift
        day_offset = int(rng.randint(0, total_days))
        order_dt = start_date + timedelta(days=day_offset)
        if order_dt.month in (11, 12) and rng.random() < 0.35:
            # Extra items in holiday months
            items_in_order = rng.choice([2, 3])
        else:
            items_in_order = rng.choices([1, 2, 3], weights=[0.58, 0.30, 0.12])[0]

        ship_delay = rng.randint(1, 7)
        ship_dt = order_dt + timedelta(days=ship_delay)

        order_id = f"RP-{order_dt.year}-{10000 + order_idx}"
        cust_id, cust_name = rng.choice(CUSTOMERS)
        segment = rng.choices(SEGMENTS, weights=SEGMENT_WEIGHTS, k=1)[0]
        region = rng.choices(region_names, weights=REGION_WEIGHTS, k=1)[0]
        state, city = rng.choice(REGIONS[region])

        for _ in range(items_in_order):
            prod_id, cat, sub_cat, prod_name, base_price, base_margin = rng.choice(PRODUCTS)
            qty = int(rng.choices([1, 2, 3, 4, 5, 7], weights=[0.30, 0.28, 0.20, 0.12, 0.06, 0.04])[0])

            # Central and Furniture tend to have heavier discounts in realistic Superstore data
            if region == "Central" and cat == "Furniture":
                discount = float(rng.choices([0.0, 0.10, 0.20, 0.30, 0.45], weights=[0.15, 0.15, 0.25, 0.25, 0.20])[0])
            elif cat == "Technology":
                discount = float(rng.choices([0.0, 0.10, 0.20], weights=[0.55, 0.25, 0.20])[0])
            else:
                discount = float(rng.choices([0.0, 0.10, 0.20, 0.30, 0.40], weights=[0.42, 0.20, 0.22, 0.10, 0.06])[0])

            unit_price = base_price * float(np_rng.uniform(0.92, 1.08))
            gross_sales = unit_price * qty
            net_sales = round(gross_sales * (1.0 - discount), 2)

            # Profit reflects base margin minus discount erosion
            effective_margin = base_margin - (discount * 0.95) + float(np_rng.normal(0, 0.03))
            profit = round(net_sales * effective_margin, 2)

            # Format dates mostly ISO, some mixed formats to test date parser
            r_fmt = rng.random()
            if r_fmt < 0.85:
                o_date_str = order_dt.strftime("%Y-%m-%d")
                s_date_str = ship_dt.strftime("%Y-%m-%d")
            elif r_fmt < 0.94:
                o_date_str = order_dt.strftime("%m/%d/%Y")
                s_date_str = ship_dt.strftime("%m/%d/%Y")
            else:
                o_date_str = order_dt.strftime("%d-%b-%Y")
                s_date_str = ship_dt.strftime("%d-%b-%Y")

            rows.append(
                {
                    "Order ID": order_id,
                    "Order Date": o_date_str,
                    "Ship Date": s_date_str,
                    "Customer ID": cust_id,
                    "Customer Name": cust_name,
                    "Segment": segment,
                    "Country": "United States",
                    "City": city,
                    "State": state,
                    "Region": region,
                    "Product ID": prod_id,
                    "Category": cat,
                    "Sub-Category": sub_cat,
                    "Product Name": prod_name,
                    "Sales": f"{net_sales:.2f}",
                    "Quantity": str(qty),
                    "Discount": f"{discount:.2f}",
                    "Profit": f"{profit:.2f}",
                }
            )

    df = pd.DataFrame(rows)

    # Inject controlled, realistic data quality issues for the cleaning pipeline:
    # 1. Currency-formatted Sales & Profit strings
    for idx in rng.sample(range(len(df)), 18):
        val = float(df.at[idx, "Sales"])
        df.at[idx, "Sales"] = f"${val:,.2f}"
    for idx in rng.sample(range(len(df)), 10):
        val = float(df.at[idx, "Profit"])
        df.at[idx, "Profit"] = f"(${abs(val):,.2f})" if val < 0 else f"${val:,.2f}"

    # 2. Missing categorical values & Ship Dates
    for idx in rng.sample(range(len(df)), 12):
        df.at[idx, "Customer Name"] = np.nan
    for idx in rng.sample(range(len(df)), 6):
        df.at[idx, "Region"] = ""
    for idx in rng.sample(range(len(df)), 8):
        df.at[idx, "Ship Date"] = np.nan

    # 3. Invalid dates & invalid numerics
    bad_date_idxs = rng.sample(range(len(df)), 4)
    for idx in bad_date_idxs:
        df.at[idx, "Order Date"] = "not_a_date"

    bad_qty_idxs = rng.sample(range(len(df)), 4)
    for idx in bad_qty_idxs:
        df.at[idx, "Quantity"] = rng.choice(["0", "-2"])

    bad_disc_idxs = rng.sample(range(len(df)), 5)
    for idx in bad_disc_idxs:
        df.at[idx, "Discount"] = rng.choice(["20", "1.35"])

    # 4. Exact duplicate rows (15 duplicates)
    dup_sample = df.sample(n=15, random_state=seed)
    df = pd.concat([df, dup_sample], ignore_index=True)

    out_path = Path(output_path)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    df.to_csv(out_path, index=False, encoding="utf-8")
    return out_path


if __name__ == "__main__":
    dest = Path(__file__).resolve().parent / "data" / "raw" / "sample_superstore_dirty.csv"
    saved = generate_sample_superstore_csv(dest)
    print(f"Generated sample dataset at: {saved}")
