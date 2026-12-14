import numpy as np
import pandas as pd
from typing import Dict, Any, List, Optional


def compute_clv_analysis(
    df: pd.DataFrame,
    rfm_customers_df: Optional[pd.DataFrame] = None,
    horizon_months: int = 12,
) -> Dict[str, Any]:
    """
    Compute Historical CLV and Estimated Future (Predicted) CLV over a configurable horizon (default 12 months).

    Methodology (Empirical-Bayes Retention-Adjusted CLV):
    1. Historical CLV = realized cumulative spend per customer.
    2. Purchase Frequency Rate = Empirical-Bayes smoothed monthly order rate combining customer
       observed rate (orders / active_months) with the population prior rate (orders + alpha) / (months + beta).
    3. Probability Alive (P_alive):
       - Repeat customers (F >= 2): Recency-hazard survival P = 1 / (1 + (recency / max(mean_interpurchase_days, 14))^1.5).
       - Single-order customers (F == 1): Empirical repeat conversion baseline decayed exponentially with recency.
    4. Shrunk Expected AOV (Gamma-Gamma style shrinkage): w * customer_AOV + (1 - w) * global_AOV, w = F / (F + 2).
    5. Predicted CLV (12m) = P_alive * (smoothed_monthly_rate * horizon_months) * shrunk_AOV.
    """
    if df.empty:
        raise ValueError("Cannot compute CLV analysis on an empty dataset.")

    ref_date = df["InvoiceDate"].max() + pd.Timedelta(days=1)

    order_totals = (
        df.groupby(["CustomerID", "InvoiceNo"])
        .agg(order_date=("InvoiceDate", "min"), order_value=("TotalPrice", "sum"))
        .reset_index()
    )

    cust = (
        order_totals.groupby("CustomerID")
        .agg(
            historical_clv=("order_value", "sum"),
            frequency=("InvoiceNo", "count"),
            first_purchase=("order_date", "min"),
            last_purchase=("order_date", "max"),
        )
        .reset_index()
    )

    cust["aov"] = cust["historical_clv"] / cust["frequency"]
    cust["lifespan_days"] = (cust["last_purchase"] - cust["first_purchase"]).dt.days.clip(lower=0)
    cust["recency_days"] = (ref_date - cust["last_purchase"]).dt.days.clip(lower=0)
    cust["observation_days"] = (ref_date - cust["first_purchase"]).dt.days.clip(lower=1)
    cust["observation_months"] = (cust["observation_days"] / 30.44).clip(lower=1.0)

    # Population priors
    global_mean_aov = float(cust["aov"].mean())
    global_repeat_rate = float((cust["frequency"] >= 2).mean())
    global_monthly_rate = float(cust["frequency"].sum() / cust["observation_months"].sum())

    # Empirical-Bayes smoothed monthly frequency rate (prior weight = 3 months)
    prior_months = 3.0
    prior_orders = global_monthly_rate * prior_months
    cust["monthly_purchase_rate"] = (cust["frequency"] + prior_orders) / (cust["observation_months"] + prior_months)

    # Mean interpurchase interval for repeat buyers
    mean_ipt = np.where(
        cust["frequency"] >= 2,
        cust["lifespan_days"] / (cust["frequency"] - 1).clip(lower=1),
        180.0,
    )
    mean_ipt = np.clip(mean_ipt, 14.0, 365.0)

    p_alive_repeat = 1.0 / (1.0 + (cust["recency_days"] / mean_ipt) ** 1.5)
    p_alive_single = max(global_repeat_rate, 0.05) * np.exp(-cust["recency_days"] / 180.0)
    cust["p_alive"] = np.where(cust["frequency"] >= 2, p_alive_repeat, p_alive_single).round(4)

    # Empirical Bayes AOV shrinkage
    w = cust["frequency"] / (cust["frequency"] + 2.0)
    cust["shrunk_aov"] = w * cust["aov"] + (1.0 - w) * global_mean_aov

    cust["expected_future_orders"] = (cust["p_alive"] * cust["monthly_purchase_rate"] * horizon_months).round(2)
    cust["predicted_clv_12m"] = (cust["expected_future_orders"] * cust["shrunk_aov"]).round(2)
    cust["historical_clv"] = cust["historical_clv"].round(2)
    cust["aov"] = cust["aov"].round(2)
    cust["total_estimated_clv"] = (cust["historical_clv"] + cust["predicted_clv_12m"]).round(2)

    # Attach RFM segment if provided
    if rfm_customers_df is not None and "Segment" in rfm_customers_df.columns:
        seg_map = rfm_customers_df.set_index("CustomerID")["Segment"].to_dict()
        cust["segment"] = cust["CustomerID"].map(seg_map).fillna("Unassigned")
    else:
        cust["segment"] = "All Customers"

    # Attach country
    country_map = df.groupby("CustomerID")["Country"].agg(lambda x: x.mode().iloc[0] if not x.mode().empty else "Unknown")
    cust["country"] = cust["CustomerID"].map(country_map).fillna("Unknown")

    # Summary KPIs
    total_hist = float(cust["historical_clv"].sum())
    total_pred = float(cust["predicted_clv_12m"].sum())
    avg_hist = float(cust["historical_clv"].mean())
    avg_pred = float(cust["predicted_clv_12m"].mean())
    median_pred = float(cust["predicted_clv_12m"].median())
    avg_lifespan = float(cust["lifespan_days"].mean())

    # Revenue concentration (Pareto curve)
    sorted_hist = cust.sort_values("historical_clv", ascending=False).reset_index(drop=True)
    sorted_pred = cust.sort_values("predicted_clv_12m", ascending=False).reset_index(drop=True)
    n_c = len(cust)

    def _share_at(df_sorted: pd.DataFrame, col: str, pct: float, total: float) -> float:
        k = max(1, int(np.ceil(n_c * pct)))
        return round(100.0 * float(df_sorted[col].iloc[:k].sum()) / max(total, 1e-6), 2)

    pareto_deciles = []
    for decile in range(10, 101, 10):
        pareto_deciles.append({
            "top_pct_customers": decile,
            "historical_revenue_share_pct": _share_at(sorted_hist, "historical_clv", decile / 100.0, total_hist),
            "predicted_clv_share_pct": _share_at(sorted_pred, "predicted_clv_12m", decile / 100.0, total_pred),
        })

    # CLV Distribution histogram (Predicted 12m CLV using quantile/nice bins)
    vals = cust["predicted_clv_12m"].values
    max_val = float(np.percentile(vals, 98)) if len(vals) > 10 else float(vals.max())
    max_val = max(max_val, 100.0)
    bins = np.linspace(0, max_val, 9).tolist() + [float("inf")]
    labels = []
    for i in range(len(bins) - 1):
        if np.isinf(bins[i + 1]):
            labels.append(f"${bins[i]:,.0f}+")
        else:
            labels.append(f"${bins[i]:,.0f}-${bins[i+1]:,.0f}")

    cust["clv_bin"] = pd.cut(cust["predicted_clv_12m"], bins=bins, labels=labels, include_lowest=True)
    dist_counts = cust["clv_bin"].value_counts().reindex(labels, fill_value=0)
    distribution = [{"bucket": str(b), "customer_count": int(cnt)} for b, cnt in dist_counts.items()]

    # CLV by segment
    by_segment = (
        cust.groupby("segment")
        .agg(
            customer_count=("CustomerID", "count"),
            avg_historical_clv=("historical_clv", "mean"),
            avg_predicted_clv=("predicted_clv_12m", "mean"),
            total_historical_clv=("historical_clv", "sum"),
            total_predicted_clv=("predicted_clv_12m", "sum"),
            avg_p_alive=("p_alive", "mean"),
            avg_lifespan_days=("lifespan_days", "mean"),
        )
        .reset_index()
        .sort_values("total_predicted_clv", ascending=False)
    )
    clv_by_segment = [
        {
            "segment": str(r["segment"]),
            "customer_count": int(r["customer_count"]),
            "avg_historical_clv": round(float(r["avg_historical_clv"]), 2),
            "avg_predicted_clv": round(float(r["avg_predicted_clv"]), 2),
            "total_historical_clv": round(float(r["total_historical_clv"]), 2),
            "total_predicted_clv": round(float(r["total_predicted_clv"]), 2),
            "avg_p_alive": round(float(r["avg_p_alive"]), 3),
            "avg_lifespan_days": round(float(r["avg_lifespan_days"]), 1),
        }
        for _, r in by_segment.iterrows()
    ]

    # Top high-value customers (top 100 for UI)
    top_customers = [
        {
            "customer_id": str(r["CustomerID"]),
            "country": str(r["country"]),
            "segment": str(r["segment"]),
            "frequency": int(r["frequency"]),
            "aov": float(r["aov"]),
            "lifespan_days": int(r["lifespan_days"]),
            "recency_days": int(r["recency_days"]),
            "p_alive": float(r["p_alive"]),
            "historical_clv": float(r["historical_clv"]),
            "predicted_clv_12m": float(r["predicted_clv_12m"]),
            "total_estimated_clv": float(r["total_estimated_clv"]),
        }
        for _, r in cust.sort_values("total_estimated_clv", ascending=False).head(150).iterrows()
    ]

    return {
        "methodology": (
            f"Historical CLV reflects realized cumulative revenue per customer. Predicted CLV estimates "
            f"future {horizon_months}-month revenue via an Empirical-Bayes retention-adjusted model: "
            f"Predicted_CLV = P(Active) × Expected_Orders_{horizon_months}m × Shrunk_AOV. "
            f"P(Active) uses interpurchase-interval survival for repeat buyers and recency-decayed repeat "
            f"probability for one-time buyers; AOV is shrunk toward the global mean ({global_mean_aov:.2f}) "
            f"to prevent small-sample inflation."
        ),
        "horizon_months": horizon_months,
        "summary": {
            "total_customers": n_c,
            "total_historical_clv": round(total_hist, 2),
            "total_predicted_clv_12m": round(total_pred, 2),
            "avg_historical_clv": round(avg_hist, 2),
            "avg_predicted_clv_12m": round(avg_pred, 2),
            "median_predicted_clv_12m": round(median_pred, 2),
            "avg_lifespan_days": round(avg_lifespan, 1),
            "avg_purchase_frequency": round(float(cust["frequency"].mean()), 2),
            "global_aov": round(global_mean_aov, 2),
            "top_20_pct_historical_share": _share_at(sorted_hist, "historical_clv", 0.20, total_hist),
            "top_20_pct_predicted_share": _share_at(sorted_pred, "predicted_clv_12m", 0.20, total_pred),
        },
        "distribution": distribution,
        "clv_by_segment": clv_by_segment,
        "pareto_concentration": pareto_deciles,
        "top_customers": top_customers,
        "customers_df": cust,
    }
