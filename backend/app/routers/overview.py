import io
import pandas as pd
import numpy as np
from fastapi import APIRouter, Depends, Query, HTTPException
from fastapi.responses import StreamingResponse
from sqlalchemy.orm import Session
from typing import Optional
from ..database import get_db
from ..services.analytics_store import store

router = APIRouter(prefix="/api", tags=["Overview & Customers"])


def compute_overview_data(
    start_date: Optional[str] = None,
    end_date: Optional[str] = None,
    country: Optional[str] = None,
    product: Optional[str] = None,
):
    try:
        df = store.get_filtered_df(start_date=start_date, end_date=end_date, country=country, product=product)
    except Exception as exc:
        raise HTTPException(status_code=400, detail=f"Invalid filter parameters: {exc}")

    if df.empty:
        return {
            "is_demo": store.active_meta.get("is_demo", False),
            "empty": True,
            "kpis": {
                "total_revenue": 0.0,
                "total_orders": 0,
                "unique_customers": 0,
                "average_order_value": 0.0,
                "retention_rate_pct": 0.0,
                "estimated_clv": 0.0,
            },
            "monthly_revenue": [],
            "daily_patterns": [],
            "top_products": [],
            "revenue_by_country": [],
            "new_vs_returning": [],
            "purchase_frequency_distribution": [],
            "revenue_by_segment": [],
        }

    # KPIs computed directly from filtered dataset
    total_revenue = round(float(df["TotalPrice"].sum()), 2)
    total_orders = int(df["InvoiceNo"].nunique())
    unique_customers = int(df["CustomerID"].nunique())
    aov = round(total_revenue / max(total_orders, 1), 2)

    orders_per_cust = df.groupby("CustomerID")["InvoiceNo"].nunique()
    retention_rate_pct = round(100.0 * float((orders_per_cust >= 2).mean()), 2)

    # Estimated CLV from CLV engine matched to filtered customers
    clv_res = store.get_clv()
    clv_df = clv_res["customers_df"]
    filtered_cids = set(df["CustomerID"].unique())
    matched_clv = clv_df.loc[clv_df["CustomerID"].isin(filtered_cids)]
    estimated_clv = round(float(matched_clv["total_estimated_clv"].mean()), 2) if not matched_clv.empty else 0.0

    # Monthly revenue trends
    df_tmp = df.copy()
    df_tmp["Month"] = df_tmp["InvoiceDate"].dt.to_period("M").astype(str)
    monthly_grp = (
        df_tmp.groupby("Month")
        .agg(
            revenue=("TotalPrice", "sum"),
            orders=("InvoiceNo", "nunique"),
            customers=("CustomerID", "nunique"),
        )
        .reset_index()
        .sort_values("Month")
    )
    monthly_revenue = [
        {
            "month": str(r["Month"]),
            "revenue": round(float(r["revenue"]), 2),
            "orders": int(r["orders"]),
            "customers": int(r["customers"]),
        }
        for _, r in monthly_grp.iterrows()
    ]

    # Daily (day of week) patterns
    day_order = ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday"]
    df_tmp["DayOfWeek"] = df_tmp["InvoiceDate"].dt.day_name()
    daily_grp = (
        df_tmp.groupby("DayOfWeek")
        .agg(revenue=("TotalPrice", "sum"), orders=("InvoiceNo", "nunique"))
        .reindex(day_order)
        .fillna(0)
        .reset_index()
    )
    daily_patterns = [
        {
            "day": str(r["DayOfWeek"])[:3],
            "full_day": str(r["DayOfWeek"]),
            "revenue": round(float(r["revenue"]), 2),
            "orders": int(r["orders"]),
        }
        for _, r in daily_grp.iterrows()
    ]

    # Top performing products
    prod_grp = (
        df.groupby(["StockCode", "Description"])
        .agg(
            revenue=("TotalPrice", "sum"),
            units_sold=("Quantity", "sum"),
            orders=("InvoiceNo", "nunique"),
        )
        .reset_index()
        .sort_values("revenue", ascending=False)
        .head(10)
    )
    top_products = [
        {
            "stock_code": str(r["StockCode"]),
            "description": str(r["Description"]),
            "revenue": round(float(r["revenue"]), 2),
            "units_sold": int(r["units_sold"]),
            "orders": int(r["orders"]),
        }
        for _, r in prod_grp.iterrows()
    ]

    # Revenue by country
    country_grp = (
        df.groupby("Country")
        .agg(
            revenue=("TotalPrice", "sum"),
            orders=("InvoiceNo", "nunique"),
            customers=("CustomerID", "nunique"),
        )
        .reset_index()
        .sort_values("revenue", ascending=False)
        .head(10)
    )
    revenue_by_country = [
        {
            "country": str(r["Country"]),
            "revenue": round(float(r["revenue"]), 2),
            "orders": int(r["orders"]),
            "customers": int(r["customers"]),
            "share_pct": round(100.0 * float(r["revenue"]) / max(total_revenue, 1.0), 2),
        }
        for _, r in country_grp.iterrows()
    ]

    # New vs Returning customers per month (based on global first purchase month in dataset)
    global_first_month = store.cleaned_df.groupby("CustomerID")["InvoiceDate"].min().dt.to_period("M")
    df_tmp["FirstMonth"] = df_tmp["CustomerID"].map(global_first_month).astype(str)
    df_tmp["CustomerType"] = np.where(df_tmp["Month"] == df_tmp["FirstMonth"], "New", "Returning")

    nvr = (
        df_tmp.groupby(["Month", "CustomerType"])["CustomerID"]
        .nunique()
        .unstack(fill_value=0)
        .reset_index()
        .sort_values("Month")
    )
    new_vs_returning = [
        {
            "month": str(r["Month"]),
            "new_customers": int(r["New"]) if "New" in r else 0,
            "returning_customers": int(r["Returning"]) if "Returning" in r else 0,
        }
        for _, r in nvr.iterrows()
    ]

    # Customer purchase frequency histogram
    freq_buckets = pd.cut(
        orders_per_cust,
        bins=[0, 1, 2, 4, 8, 100000],
        labels=["1 order", "2 orders", "3-4 orders", "5-8 orders", "9+ orders"],
    )
    freq_counts = freq_buckets.value_counts().reindex(["1 order", "2 orders", "3-4 orders", "5-8 orders", "9+ orders"], fill_value=0)
    purchase_frequency_distribution = [
        {"bucket": str(k), "customers": int(v)} for k, v in freq_counts.items()
    ]

    # Revenue contribution by RFM segment
    rfm_res = store.get_rfm()
    seg_map = rfm_res["customers_df"].set_index("CustomerID")["Segment"].to_dict()
    df_tmp["Segment"] = df_tmp["CustomerID"].map(seg_map).fillna("Unassigned")
    seg_grp = (
        df_tmp.groupby("Segment")
        .agg(revenue=("TotalPrice", "sum"), customers=("CustomerID", "nunique"))
        .reset_index()
        .sort_values("revenue", ascending=False)
    )
    revenue_by_segment = [
        {
            "segment": str(r["Segment"]),
            "revenue": round(float(r["revenue"]), 2),
            "customers": int(r["customers"]),
            "share_pct": round(100.0 * float(r["revenue"]) / max(total_revenue, 1.0), 2),
        }
        for _, r in seg_grp.iterrows()
    ]

    return {
        "is_demo": store.active_meta.get("is_demo", False),
        "empty": False,
        "kpis": {
            "total_revenue": total_revenue,
            "total_orders": total_orders,
            "unique_customers": unique_customers,
            "average_order_value": aov,
            "retention_rate_pct": retention_rate_pct,
            "estimated_clv": estimated_clv,
        },
        "monthly_revenue": monthly_revenue,
        "daily_patterns": daily_patterns,
        "top_products": top_products,
        "revenue_by_country": revenue_by_country,
        "new_vs_returning": new_vs_returning,
        "purchase_frequency_distribution": purchase_frequency_distribution,
        "revenue_by_segment": revenue_by_segment,
    }


@router.get("/overview")
def get_overview(
    start_date: Optional[str] = Query(default=None),
    end_date: Optional[str] = Query(default=None),
    country: Optional[str] = Query(default=None),
    product: Optional[str] = Query(default=None),
    db: Session = Depends(get_db),
):
    store.ensure_loaded(db)
    return compute_overview_data(
        start_date=start_date,
        end_date=end_date,
        country=country,
        product=product,
    )


def _build_customer_directory(
    search: Optional[str] = None,
    country: Optional[str] = None,
    segment: Optional[str] = None,
    risk_tier: Optional[str] = None,
) -> pd.DataFrame:
    rfm_df = store.get_rfm()["customers_df"][["CustomerID", "Recency", "Frequency", "Monetary", "AOV", "Segment", "Country", "FirstPurchase", "LastPurchase"]].copy()
    clv_df = store.get_clv()["customers_df"][["CustomerID", "historical_clv", "predicted_clv_12m", "total_estimated_clv", "p_alive", "lifespan_days"]].copy()
    churn_df = pd.DataFrame(store.get_churn()["all_customer_risks"])[["customer_id", "churn_risk_probability", "risk_tier"]].rename(columns={"customer_id": "CustomerID"})

    merged = rfm_df.merge(clv_df, on="CustomerID", how="left").merge(churn_df, on="CustomerID", how="left")
    merged["first_purchase"] = merged["FirstPurchase"].dt.strftime("%Y-%m-%d")
    merged["last_purchase"] = merged["LastPurchase"].dt.strftime("%Y-%m-%d")

    if search:
        s = search.strip().lower()
        merged = merged.loc[
            merged["CustomerID"].str.lower().str.contains(s, na=False)
            | merged["Country"].str.lower().str.contains(s, na=False)
            | merged["Segment"].str.lower().str.contains(s, na=False)
        ]
    if country and country.lower() != "all":
        merged = merged.loc[merged["Country"] == country]
    if segment and segment.lower() != "all":
        merged = merged.loc[merged["Segment"] == segment]
    if risk_tier and risk_tier.lower() != "all":
        merged = merged.loc[merged["risk_tier"] == risk_tier]

    return merged.sort_values("Monetary", ascending=False)


@router.get("/customers")
def get_customers_directory(
    search: Optional[str] = Query(default=None),
    country: Optional[str] = Query(default=None),
    segment: Optional[str] = Query(default=None),
    risk_tier: Optional[str] = Query(default=None),
    limit: int = Query(default=50, ge=1, le=500),
    offset: int = Query(default=0, ge=0),
    db: Session = Depends(get_db),
):
    store.ensure_loaded(db)
    df = _build_customer_directory(search=search, country=country, segment=segment, risk_tier=risk_tier)
    total = int(len(df))
    page = df.iloc[offset : offset + limit]
    rows = [
        {
            "customer_id": str(r["CustomerID"]),
            "country": str(r["Country"]),
            "segment": str(r["Segment"]),
            "recency_days": int(r["Recency"]),
            "frequency": int(r["Frequency"]),
            "monetary": round(float(r["Monetary"]), 2),
            "aov": round(float(r["AOV"]), 2),
            "historical_clv": round(float(r["historical_clv"]), 2),
            "predicted_clv_12m": round(float(r["predicted_clv_12m"]), 2),
            "total_estimated_clv": round(float(r["total_estimated_clv"]), 2),
            "p_alive": round(float(r["p_alive"]), 3),
            "lifespan_days": int(r["lifespan_days"]),
            "churn_risk_probability": round(float(r["churn_risk_probability"]), 4) if pd.notna(r["churn_risk_probability"]) else None,
            "risk_tier": str(r["risk_tier"]) if pd.notna(r["risk_tier"]) else "N/A",
            "first_purchase": str(r["first_purchase"]),
            "last_purchase": str(r["last_purchase"]),
        }
        for _, r in page.iterrows()
    ]
    return {"total": total, "offset": offset, "limit": limit, "customers": rows}


@router.get("/customers/export")
def export_customers_csv(
    search: Optional[str] = Query(default=None),
    country: Optional[str] = Query(default=None),
    segment: Optional[str] = Query(default=None),
    risk_tier: Optional[str] = Query(default=None),
    db: Session = Depends(get_db),
):
    store.ensure_loaded(db)
    df = _build_customer_directory(search=search, country=country, segment=segment, risk_tier=risk_tier)
    export_cols = [
        "CustomerID", "Country", "Segment", "Recency", "Frequency", "Monetary", "AOV",
        "historical_clv", "predicted_clv_12m", "total_estimated_clv", "p_alive", "lifespan_days",
        "churn_risk_probability", "risk_tier", "first_purchase", "last_purchase"
    ]
    csv_buf = io.StringIO()
    df[export_cols].to_csv(csv_buf, index=False)
    csv_buf.seek(0)
    return StreamingResponse(
        iter([csv_buf.getvalue()]),
        media_type="text/csv",
        headers={"Content-Disposition": "attachment; filename=customeriq_customers.csv"},
    )
