import pandas as pd
import numpy as np
from typing import Dict, Any, List, Optional


def compute_cohort_analysis(df: pd.DataFrame) -> Dict[str, Any]:
    """
    Build monthly acquisition cohorts based on each customer's first purchase month.
    Calculates:
    - Monthly customer retention matrix (% of cohort active in month t)
    - Repeat purchase rate (% of cohort with >= 2 distinct orders)
    - Period-over-period retention comparison (early vs recent cohorts)
    - Drop-off pattern diagnostics
    """
    if df.empty:
        raise ValueError("Cannot compute cohort analysis on an empty dataset.")

    work = df[["CustomerID", "InvoiceNo", "InvoiceDate", "TotalPrice"]].copy()
    work["InvoiceMonth"] = work["InvoiceDate"].dt.to_period("M")

    # First purchase month per customer
    first_purchase = work.groupby("CustomerID")["InvoiceMonth"].min().rename("CohortMonth")
    work = work.join(first_purchase, on="CustomerID")

    # Offset in months
    work["CohortIndex"] = (
        (work["InvoiceMonth"].dt.year - work["CohortMonth"].dt.year) * 12
        + (work["InvoiceMonth"].dt.month - work["CohortMonth"].dt.month)
    )

    cohort_counts = (
        work.groupby(["CohortMonth", "CohortIndex"])["CustomerID"]
        .nunique()
        .unstack(fill_value=0)
    )

    # Sort chronologically
    cohort_counts = cohort_counts.sort_index()
    if 0 not in cohort_counts.columns:
        raise ValueError("Cohort index 0 is missing from cohort aggregation.")

    cohort_sizes = cohort_counts[0].replace(0, np.nan)
    retention_matrix = cohort_counts.divide(cohort_sizes, axis=0) * 100.0
    retention_matrix = retention_matrix.round(2)

    # Repeat purchase rates (customers with >= 2 distinct invoices)
    cust_orders = work.groupby(["CohortMonth", "CustomerID"])["InvoiceNo"].nunique().reset_index()
    cust_orders["is_repeat"] = cust_orders["InvoiceNo"] >= 2
    repeat_by_cohort = cust_orders.groupby("CohortMonth").agg(
        total_customers=("CustomerID", "count"),
        repeat_customers=("is_repeat", "sum"),
    )
    repeat_by_cohort["repeat_rate_pct"] = (
        100.0 * repeat_by_cohort["repeat_customers"] / repeat_by_cohort["total_customers"]
    ).round(2)

    overall_orders = work.groupby("CustomerID")["InvoiceNo"].nunique()
    overall_repeat_rate = round(100.0 * float((overall_orders >= 2).mean()), 2)

    # Build structured heatmap rows
    max_index = int(retention_matrix.columns.max())
    heatmap_rows: List[Dict[str, Any]] = []
    for cohort_period, row in retention_matrix.iterrows():
        c_str = str(cohort_period)
        c_size = int(cohort_counts.loc[cohort_period, 0])
        rep_rate = float(repeat_by_cohort.loc[cohort_period, "repeat_rate_pct"]) if cohort_period in repeat_by_cohort.index else 0.0
        months_data: Dict[str, Optional[float]] = {}
        for idx in range(max_index + 1):
            if idx in row.index and not pd.isna(row[idx]) and cohort_counts.loc[cohort_period, idx] > 0:
                months_data[f"M{idx}"] = float(row[idx])
            elif idx in row.index and (cohort_period + idx) <= work["InvoiceMonth"].max():
                months_data[f"M{idx}"] = 0.0
            else:
                months_data[f"M{idx}"] = None

        heatmap_rows.append({
            "cohort": c_str,
            "cohort_size": c_size,
            "repeat_purchase_rate_pct": rep_rate,
            "retention": months_data,
        })

    # Average retention curve across cohorts where the month offset was observable
    avg_retention_curve: List[Dict[str, Any]] = []
    latest_month = work["InvoiceMonth"].max()
    for idx in range(max_index + 1):
        valid_values = []
        for cohort_period in retention_matrix.index:
            if (cohort_period + idx) <= latest_month and idx in retention_matrix.columns:
                val = retention_matrix.loc[cohort_period, idx]
                if not pd.isna(val):
                    valid_values.append(float(val))
        if valid_values:
            avg_retention_curve.append({
                "month_offset": idx,
                "label": f"M{idx}",
                "avg_retention_pct": round(float(np.mean(valid_values)), 2),
                "cohorts_observed": len(valid_values),
            })

    # Drop-off analysis
    drop_offs = []
    for i in range(1, len(avg_retention_curve)):
        prev = avg_retention_curve[i - 1]["avg_retention_pct"]
        curr = avg_retention_curve[i]["avg_retention_pct"]
        drop = round(prev - curr, 2)
        drop_offs.append({
            "transition": f"M{i-1} -> M{i}",
            "from_pct": prev,
            "to_pct": curr,
            "drop_pct_points": drop,
        })
    largest_drop = max(drop_offs, key=lambda d: d["drop_pct_points"]) if drop_offs else None

    # Compare early vs recent cohorts at M1 (and M2/M3 if available)
    valid_m1 = [
        (r["cohort"], r["retention"].get("M1"))
        for r in heatmap_rows
        if r["retention"].get("M1") is not None
    ]
    period_comparison = None
    if len(valid_m1) >= 4:
        mid = len(valid_m1) // 2
        early = [v for _, v in valid_m1[:mid]]
        recent = [v for _, v in valid_m1[mid:]]
        early_avg = round(float(np.mean(early)), 2)
        recent_avg = round(float(np.mean(recent)), 2)
        period_comparison = {
            "early_cohorts_range": f"{valid_m1[0][0]} to {valid_m1[mid - 1][0]}",
            "recent_cohorts_range": f"{valid_m1[mid][0]} to {valid_m1[-1][0]}",
            "early_m1_retention_pct": early_avg,
            "recent_m1_retention_pct": recent_avg,
            "delta_pct_points": round(recent_avg - early_avg, 2),
        }

    return {
        "methodology": (
            "Acquisition cohorts are defined by each customer's first valid transaction month (M0). "
            "Monthly retention at offset Mt equals (unique active customers from cohort in month M0+t) / "
            "(cohort size at M0) * 100. Unobserved future months relative to dataset end are left null."
        ),
        "total_cohorts": len(heatmap_rows),
        "max_month_offset": max_index,
        "overall_repeat_purchase_rate_pct": overall_repeat_rate,
        "m1_avg_retention_pct": avg_retention_curve[1]["avg_retention_pct"] if len(avg_retention_curve) > 1 else 0.0,
        "largest_drop_off": largest_drop,
        "period_comparison": period_comparison,
        "avg_retention_curve": avg_retention_curve,
        "drop_offs": drop_offs,
        "heatmap": heatmap_rows,
    }
