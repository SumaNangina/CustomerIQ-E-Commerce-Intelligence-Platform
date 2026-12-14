import pandas as pd
import numpy as np
from typing import Dict, Any, Tuple


def clean_transactions(raw_df: pd.DataFrame) -> Tuple[pd.DataFrame, Dict[str, Any]]:
    """
    Execute a transparent, auditable data cleaning pipeline on UCI Online Retail data:
    1. Data type correction (InvoiceDate -> datetime, Quantity -> numeric, UnitPrice -> numeric)
    2. Missing-value detection & treatment (drop missing CustomerID, fill missing Description)
    3. Duplicate transaction removal
    4. Cancellation & negative quantity analysis (InvoiceNo starting with 'C' or Quantity <= 0)
    5. Non-positive UnitPrice removal
    6. Outlier detection (IQR-based flagging & optional capping summary)
    7. Feature engineering (TotalPrice, Year, Month, DayOfWeek, Hour)
    """
    df = raw_df.copy()
    raw_rows = int(len(df))

    # 1. Data type correction
    df["InvoiceNo"] = df["InvoiceNo"].astype(str).str.strip()
    df["StockCode"] = df["StockCode"].astype(str).str.strip()
    df["Country"] = df["Country"].astype(str).str.strip()
    df["InvoiceDate"] = pd.to_datetime(df["InvoiceDate"], errors="coerce")
    df["Quantity"] = pd.to_numeric(df["Quantity"], errors="coerce")
    df["UnitPrice"] = pd.to_numeric(df["UnitPrice"], errors="coerce")

    invalid_dates = int(df["InvoiceDate"].isna().sum())
    df = df.dropna(subset=["InvoiceDate", "Quantity", "UnitPrice"])

    # 2. Missing value detection & treatment
    missing_customer_id = int(df["CustomerID"].isna().sum())
    missing_description = int(df["Description"].isna().sum())
    df["Description"] = df["Description"].fillna("UNKNOWN PRODUCT").astype(str).str.strip()
    df = df.dropna(subset=["CustomerID"])
    df["CustomerID"] = df["CustomerID"].astype(str).str.replace(r"\.0$", "", regex=True).str.strip()

    # 3. Duplicate transaction handling
    duplicate_rows = int(df.duplicated().sum())
    df = df.drop_duplicates()

    # 4. Cancellation & negative quantity analysis
    is_cancel_invoice = df["InvoiceNo"].str.upper().str.startswith("C")
    is_neg_qty = df["Quantity"] <= 0
    cancellation_mask = is_cancel_invoice | is_neg_qty
    cancellation_count = int(cancellation_mask.sum())
    cancellation_value = float((df.loc[cancellation_mask, "Quantity"] * df.loc[cancellation_mask, "UnitPrice"]).abs().sum())

    # Keep only valid completed purchases for revenue/RFM/cohort/CLV
    df = df.loc[~cancellation_mask].copy()

    # 5. Non-positive UnitPrice removal
    zero_or_neg_price = int((df["UnitPrice"] <= 0).sum())
    df = df.loc[df["UnitPrice"] > 0].copy()

    # 6. Feature engineering
    df["Quantity"] = df["Quantity"].astype(int)
    df["UnitPrice"] = df["UnitPrice"].astype(float)
    df["TotalPrice"] = (df["Quantity"] * df["UnitPrice"]).round(2)

    # 7. Outlier detection using IQR on TotalPrice
    q1 = float(df["TotalPrice"].quantile(0.25))
    q3 = float(df["TotalPrice"].quantile(0.75))
    iqr = q3 - q1
    upper_fence = q3 + 3.0 * iqr  # 3x IQR for extreme e-commerce wholesale outliers
    outlier_count = int((df["TotalPrice"] > upper_fence).sum())

    summary: Dict[str, Any] = {
        "raw_rows": raw_rows,
        "cleaned_rows": int(len(df)),
        "removed_rows": raw_rows - int(len(df)),
        "invalid_dates_removed": invalid_dates,
        "missing_customer_id_removed": missing_customer_id,
        "missing_description_filled": missing_description,
        "duplicate_rows_removed": duplicate_rows,
        "cancellation_rows_removed": cancellation_count,
        "cancellation_gross_value": round(cancellation_value, 2),
        "zero_or_negative_price_removed": zero_or_neg_price,
        "extreme_outliers_detected": outlier_count,
        "outlier_upper_fence": round(upper_fence, 2),
        "unique_customers": int(df["CustomerID"].nunique()),
        "unique_invoices": int(df["InvoiceNo"].nunique()),
        "unique_products": int(df["StockCode"].nunique()),
        "date_range": {
            "start": df["InvoiceDate"].min().isoformat() if len(df) > 0 else None,
            "end": df["InvoiceDate"].max().isoformat() if len(df) > 0 else None,
        },
    }

    return df, summary
