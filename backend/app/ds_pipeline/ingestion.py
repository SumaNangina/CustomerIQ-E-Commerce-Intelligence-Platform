import io
import numpy as np
import pandas as pd
from datetime import datetime, timedelta
from typing import Tuple, List

REQUIRED_COLUMNS = [
    "InvoiceNo",
    "StockCode",
    "Description",
    "Quantity",
    "InvoiceDate",
    "UnitPrice",
    "CustomerID",
    "Country",
]

COLUMN_ALIASES = {
    "invoiceno": "InvoiceNo",
    "invoice_no": "InvoiceNo",
    "invoice": "InvoiceNo",
    "stockcode": "StockCode",
    "stock_code": "StockCode",
    "description": "Description",
    "quantity": "Quantity",
    "invoicedate": "InvoiceDate",
    "invoice_date": "InvoiceDate",
    "unitprice": "UnitPrice",
    "unit_price": "UnitPrice",
    "price": "UnitPrice",
    "customerid": "CustomerID",
    "customer_id": "CustomerID",
    "country": "Country",
}


def normalize_columns(df: pd.DataFrame) -> pd.DataFrame:
    rename_map = {}
    for col in df.columns:
        key = str(col).strip().lower().replace(" ", "")
        if key in COLUMN_ALIASES:
            rename_map[col] = COLUMN_ALIASES[key]
        else:
            key_under = str(col).strip().lower().replace(" ", "_")
            if key_under in COLUMN_ALIASES:
                rename_map[col] = COLUMN_ALIASES[key_under]
    return df.rename(columns=rename_map)


def validate_schema(df: pd.DataFrame) -> Tuple[bool, List[str]]:
    missing = [c for c in REQUIRED_COLUMNS if c not in df.columns]
    return len(missing) == 0, missing


def parse_uploaded_file(file_bytes: bytes, filename: str) -> pd.DataFrame:
    lower = filename.lower()
    if lower.endswith(".csv"):
        try:
            df = pd.read_csv(io.BytesIO(file_bytes), encoding="utf-8")
        except UnicodeDecodeError:
            df = pd.read_csv(io.BytesIO(file_bytes), encoding="ISO-8859-1")
    elif lower.endswith((".xlsx", ".xls")):
        df = pd.read_excel(io.BytesIO(file_bytes))
    else:
        raise ValueError("Unsupported file format. Please upload a .csv or .xlsx file.")

    df = normalize_columns(df)
    valid, missing = validate_schema(df)
    if not valid:
        raise ValueError(f"Missing required UCI Online Retail columns: {', '.join(missing)}")
    return df


def generate_demo_dataset(seed: int = 42, n_customers: int = 650) -> pd.DataFrame:
    """
    Generate a realistic, clearly-labeled demo e-commerce dataset matching the
    UCI Online Retail schema, including real-world data quality issues
    (missing CustomerIDs, duplicates, cancellations, and price/quantity outliers)
    so the full cleaning & DS pipeline executes authentically.
    """
    rng = np.random.default_rng(seed)

    products = [
        ("85123A", "WHITE HANGING HEART T-LIGHT HOLDER", 2.55),
        ("71053", "WHITE METAL LANTERN", 3.39),
        ("84406B", "CREAM CUPID HEARTS COAT HANGER", 2.75),
        ("84029G", "KNITTED UNION FLAG HOT WATER BOTTLE", 3.39),
        ("22752", "SET 7 BABUSHKA NESTING BOXES", 7.65),
        ("21730", "GLASS STAR FROSTED T-LIGHT HOLDER", 4.25),
        ("22633", "HAND WARMER UNION JACK", 1.85),
        ("22423", "REGENCY CAKESTAND 3 TIER", 12.75),
        ("47566", "PARTY BUNTING", 4.95),
        ("84879", "ASSORTED COLOUR BIRD ORNAMENT", 1.69),
        ("22197", "POPCORN HOLDER", 0.85),
        ("23084", "RABBIT NIGHT LIGHT", 2.08),
        ("22086", "PAPER CHAIN KIT 50'S CHRISTMAS", 2.95),
        ("22960", "JAM MAKING SET WITH JARS", 4.25),
        ("21212", "PACK OF 72 RETROSPOT CAKE CASES", 0.55),
        ("22386", "JUMBO BAG PINK POLKADOT", 2.08),
        ("20725", "LUNCH BAG RED RETROSPOT", 1.65),
        ("22469", "HEART OF WICKER SMALL", 1.65),
        ("21137", "BLACK RECORD COVER FRAME", 3.75),
        ("22720", "SET OF 3 CAKE TINS PANTRY DESIGN", 4.95),
    ]

    countries = ["United Kingdom", "Germany", "France", "EIRE", "Spain", "Netherlands", "Belgium", "Switzerland"]
    country_probs = [0.76, 0.06, 0.05, 0.04, 0.03, 0.025, 0.02, 0.015]

    start_date = datetime(2025, 1, 1, 8, 0, 0)
    end_date = datetime(2025, 12, 10, 18, 0, 0)
    total_days = (end_date - start_date).days

    rows = []
    invoice_counter = 536365

    for c_idx in range(n_customers):
        cust_id = f"{12347 + c_idx}"
        country = rng.choice(countries, p=country_probs)

        # Customer archetype determines purchase frequency and basket size
        archetype = rng.choice(["champion", "loyal", "potential", "at_risk", "hibernating"], p=[0.14, 0.24, 0.25, 0.20, 0.17])
        if archetype == "champion":
            n_orders = int(rng.integers(7, 16))
            max_day = total_days
            min_day = 0
        elif archetype == "loyal":
            n_orders = int(rng.integers(4, 9))
            max_day = total_days
            min_day = 0
        elif archetype == "potential":
            n_orders = int(rng.integers(2, 5))
            min_day = int(total_days * 0.45)
            max_day = total_days
        elif archetype == "at_risk":
            n_orders = int(rng.integers(2, 6))
            min_day = 0
            max_day = int(total_days * 0.65)
        else:
            n_orders = int(rng.integers(1, 3))
            min_day = 0
            max_day = int(total_days * 0.45)

        order_days = sorted(rng.integers(min_day, max(min_day + 1, max_day), size=n_orders))
        for day_offset in order_days:
            invoice_counter += 1
            inv_no = str(invoice_counter)
            inv_date = start_date + timedelta(
                days=int(day_offset),
                hours=int(rng.integers(8, 20)),
                minutes=int(rng.integers(0, 60)),
            )
            n_items = int(rng.integers(1, 6))
            chosen_indices = rng.choice(len(products), size=min(n_items, len(products)), replace=False)
            for p_idx in chosen_indices:
                code, desc, base_price = products[p_idx]
                qty = int(rng.integers(1, 20))
                if archetype == "champion":
                    qty = int(qty * rng.uniform(1.2, 2.2))
                unit_price = round(float(base_price * rng.uniform(0.95, 1.08)), 2)
                rows.append({
                    "InvoiceNo": inv_no,
                    "StockCode": code,
                    "Description": desc,
                    "Quantity": qty,
                    "InvoiceDate": inv_date,
                    "UnitPrice": unit_price,
                    "CustomerID": cust_id,
                    "Country": country,
                })

            # ~3% chance of a cancellation invoice
            if rng.random() < 0.03:
                invoice_counter += 1
                code, desc, base_price = products[chosen_indices[0]]
                rows.append({
                    "InvoiceNo": f"C{invoice_counter}",
                    "StockCode": code,
                    "Description": desc,
                    "Quantity": -int(rng.integers(1, 5)),
                    "InvoiceDate": inv_date + timedelta(hours=2),
                    "UnitPrice": base_price,
                    "CustomerID": cust_id,
                    "Country": country,
                })

    df = pd.DataFrame(rows)

    # Inject realistic missing CustomerIDs (~4%)
    missing_mask = rng.random(len(df)) < 0.04
    df.loc[missing_mask, "CustomerID"] = np.nan

    # Inject a few duplicate rows (~0.8%)
    dup_sample = df.sample(frac=0.008, random_state=seed)
    df = pd.concat([df, dup_sample], ignore_index=True)

    # Inject a few extreme quantity/price outliers
    if len(df) > 20:
        df.loc[df.index[0], "Quantity"] = 5000
        df.loc[df.index[1], "UnitPrice"] = 0.0

    return df
