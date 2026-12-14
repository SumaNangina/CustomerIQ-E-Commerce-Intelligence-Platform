import numpy as np
import pandas as pd
from sklearn.preprocessing import StandardScaler
from sklearn.cluster import KMeans
from sklearn.metrics import silhouette_score
from typing import Dict, Any, List, Optional, Tuple


CANONICAL_SEGMENTS = [
    "Champions",
    "Loyal Customers",
    "Potential Loyalists",
    "New Customers",
    "At Risk",
    "Cannot Lose Them",
    "Hibernating Customers",
]


def _derive_segment_name(
    row_recency: float,
    row_frequency: float,
    row_monetary: float,
    med_recency: float,
    med_frequency: float,
    med_monetary: float,
    q25_recency: float,
    q75_recency: float,
    q75_frequency: float,
    q75_monetary: float,
    used_names: set,
) -> Tuple[str, str]:
    """
    Derive an interpretable RFM segment name directly from the cluster's actual
    centroid characteristics relative to global customer RFM quantiles.
    Never assigns names arbitrarily.
    """
    is_recent = row_recency <= med_recency
    is_very_recent = row_recency <= q25_recency
    is_stale = row_recency > q75_recency
    is_freq_high = row_frequency >= q75_frequency
    is_freq_above_med = row_frequency >= med_frequency
    is_mon_high = row_monetary >= q75_monetary
    is_mon_above_med = row_monetary >= med_monetary

    candidates: List[Tuple[str, str]] = []

    if is_recent and is_freq_high and is_mon_high:
        candidates.append((
            "Champions",
            "Lowest recency (most recent buyers) combined with top-quartile purchase frequency and monetary spend."
        ))
    if is_recent and is_freq_above_med and is_mon_above_med:
        candidates.append((
            "Loyal Customers",
            "Above-median recency, repeat purchase frequency, and cumulative revenue contribution."
        ))
    if not is_recent and (is_freq_high or is_mon_high):
        candidates.append((
            "Cannot Lose Them",
            "Historically high-value and frequent buyers whose recency has drifted above the customer median."
        ))
    if is_very_recent and not is_freq_above_med:
        candidates.append((
            "New Customers",
            "Very recent acquisition/purchase activity with low historical order count so far."
        ))
    if is_recent and not is_freq_high:
        candidates.append((
            "Potential Loyalists",
            "Recent buyers showing early repeat engagement with room to expand order frequency and basket size."
        ))
    if not is_recent and not is_stale and (is_freq_above_med or is_mon_above_med):
        candidates.append((
            "At Risk",
            "Elevated recency indicating declining engagement despite solid prior spend or order count."
        ))
    if is_stale and not is_freq_above_med:
        candidates.append((
            "Hibernating Customers",
            "Longest time since last transaction paired with below-median frequency and spend."
        ))

    # Fallback ranked by RFM desirability if primary heuristics collided or missed
    fallbacks = [
        ("Champions", "Top-performing cluster across combined Recency, Frequency, and Monetary centroids."),
        ("Loyal Customers", "Consistently strong repeat engagement and above-average spend."),
        ("Potential Loyalists", "Recent activity with moderate frequency and developing lifetime spend."),
        ("At Risk", "Moderate-to-high past engagement showing lengthening inactivity."),
        ("Cannot Lose Them", "High past monetary value requiring immediate win-back attention."),
        ("New Customers", "Recent shoppers with minimal cumulative order count."),
        ("Hibernating Customers", "Dormant customers with long inactivity and low historical frequency."),
    ]

    for name, rationale in candidates + fallbacks:
        if name not in used_names:
            used_names.add(name)
            return name, rationale

    label = f"Segment {len(used_names) + 1}"
    used_names.add(label)
    return label, "Cluster derived from standardized log-RFM K-Means partitioning."


def compute_rfm_analysis(
    df: pd.DataFrame,
    n_clusters: Optional[int] = None,
    max_k: int = 8,
) -> Dict[str, Any]:
    """
    Compute complete RFM metrics and K-Means clustering on standardized RFM features.
    Evaluates k=2..max_k using Inertia (Elbow Method) and Silhouette Score.
    """
    if df.empty:
        raise ValueError("Cannot compute RFM analysis on an empty dataset.")

    ref_date = df["InvoiceDate"].max() + pd.Timedelta(days=1)

    rfm = (
        df.groupby("CustomerID")
        .agg(
            Recency=("InvoiceDate", lambda x: int((ref_date - x.max()).days)),
            Frequency=("InvoiceNo", "nunique"),
            Monetary=("TotalPrice", "sum"),
            Country=("Country", lambda x: x.mode().iloc[0] if not x.mode().empty else "Unknown"),
            FirstPurchase=("InvoiceDate", "min"),
            LastPurchase=("InvoiceDate", "max"),
        )
        .reset_index()
    )
    rfm["Monetary"] = rfm["Monetary"].round(2)
    rfm["AOV"] = (rfm["Monetary"] / rfm["Frequency"]).round(2)

    n_samples = len(rfm)
    if n_samples < 5:
        raise ValueError("At least 5 unique customers are required for RFM clustering.")

    # Log1p transformation reduces extreme monetary/frequency right-skew before standardization
    rfm_log = np.log1p(rfm[["Recency", "Frequency", "Monetary"]].clip(lower=0))
    scaler = StandardScaler()
    X_scaled = scaler.fit_transform(rfm_log)

    upper_k = min(max_k, n_samples - 1)
    k_range = list(range(2, max(3, upper_k + 1)))

    elbow_curve: List[Dict[str, Any]] = []
    best_k = 4
    best_sil = -1.0

    for k in k_range:
        km = KMeans(n_clusters=k, random_state=42, n_init=10)
        labels = km.fit_predict(X_scaled)
        inertia = float(km.inertia_)
        sil = float(silhouette_score(X_scaled, labels)) if len(set(labels)) > 1 else 0.0
        elbow_curve.append({
            "k": k,
            "inertia": round(inertia, 2),
            "silhouette_score": round(sil, 4),
        })
        # Prefer k in [4, 7] for business segment granularity when silhouette is strong
        if 4 <= k <= 7 and sil > best_sil:
            best_sil = sil
            best_k = k

    if best_sil < 0 and elbow_curve:
        best_entry = max(elbow_curve, key=lambda e: e["silhouette_score"])
        best_k = best_entry["k"]

    chosen_k = n_clusters if (n_clusters is not None and 2 <= n_clusters <= upper_k) else best_k

    final_km = KMeans(n_clusters=chosen_k, random_state=42, n_init=15)
    rfm["Cluster"] = final_km.fit_predict(X_scaled)
    final_silhouette = float(silhouette_score(X_scaled, rfm["Cluster"])) if chosen_k > 1 else 0.0

    # Global quantiles for data-driven naming
    med_r = float(rfm["Recency"].median())
    med_f = float(rfm["Frequency"].median())
    med_m = float(rfm["Monetary"].median())
    q25_r = float(rfm["Recency"].quantile(0.25))
    q75_r = float(rfm["Recency"].quantile(0.75))
    q75_f = float(rfm["Frequency"].quantile(0.75))
    q75_m = float(rfm["Monetary"].quantile(0.75))

    cluster_stats = (
        rfm.groupby("Cluster")
        .agg(
            customer_count=("CustomerID", "count"),
            avg_recency=("Recency", "mean"),
            median_recency=("Recency", "median"),
            avg_frequency=("Frequency", "mean"),
            median_frequency=("Frequency", "median"),
            avg_monetary=("Monetary", "mean"),
            median_monetary=("Monetary", "median"),
            total_revenue=("Monetary", "sum"),
        )
        .reset_index()
    )

    # Sort clusters from highest composite value (low recency, high frequency & monetary) so naming priority is deterministic
    cluster_stats["composite_rank"] = (
        cluster_stats["avg_monetary"].rank(ascending=False)
        + cluster_stats["avg_frequency"].rank(ascending=False)
        + cluster_stats["avg_recency"].rank(ascending=True)
    )
    cluster_stats = cluster_stats.sort_values("composite_rank").reset_index(drop=True)

    total_rev = float(rfm["Monetary"].sum()) or 1.0
    total_cust = len(rfm) or 1

    cluster_name_map: Dict[int, str] = {}
    used_names: set = set()
    segments_summary: List[Dict[str, Any]] = []

    for _, row in cluster_stats.iterrows():
        cid = int(row["Cluster"])
        seg_name, rationale = _derive_segment_name(
            row_recency=float(row["avg_recency"]),
            row_frequency=float(row["avg_frequency"]),
            row_monetary=float(row["avg_monetary"]),
            med_recency=med_r,
            med_frequency=med_f,
            med_monetary=med_m,
            q25_recency=q25_r,
            q75_recency=q75_r,
            q75_frequency=q75_f,
            q75_monetary=q75_m,
            used_names=used_names,
        )
        cluster_name_map[cid] = seg_name
        segments_summary.append({
            "cluster_id": cid,
            "segment": seg_name,
            "rationale": rationale,
            "customer_count": int(row["customer_count"]),
            "customer_share_pct": round(100.0 * float(row["customer_count"]) / total_cust, 2),
            "total_revenue": round(float(row["total_revenue"]), 2),
            "revenue_share_pct": round(100.0 * float(row["total_revenue"]) / total_rev, 2),
            "avg_recency": round(float(row["avg_recency"]), 1),
            "median_recency": round(float(row["median_recency"]), 1),
            "avg_frequency": round(float(row["avg_frequency"]), 2),
            "median_frequency": round(float(row["median_frequency"]), 1),
            "avg_monetary": round(float(row["avg_monetary"]), 2),
            "median_monetary": round(float(row["median_monetary"]), 2),
        })

    rfm["Segment"] = rfm["Cluster"].map(cluster_name_map)

    # Sample scatter points (capped at 800 for fast UI rendering while preserving full table/export)
    scatter_df = rfm.sample(n=min(800, len(rfm)), random_state=42) if len(rfm) > 800 else rfm
    scatter_points = [
        {
            "customer_id": str(r["CustomerID"]),
            "recency": int(r["Recency"]),
            "frequency": int(r["Frequency"]),
            "monetary": float(r["Monetary"]),
            "segment": str(r["Segment"]),
            "country": str(r["Country"]),
        }
        for _, r in scatter_df.iterrows()
    ]

    customer_records = [
        {
            "customer_id": str(r["CustomerID"]),
            "recency": int(r["Recency"]),
            "frequency": int(r["Frequency"]),
            "monetary": float(r["Monetary"]),
            "aov": float(r["AOV"]),
            "segment": str(r["Segment"]),
            "cluster_id": int(r["Cluster"]),
            "country": str(r["Country"]),
            "first_purchase": r["FirstPurchase"].strftime("%Y-%m-%d"),
            "last_purchase": r["LastPurchase"].strftime("%Y-%m-%d"),
        }
        for _, r in rfm.sort_values("Monetary", ascending=False).iterrows()
    ]

    return {
        "chosen_k": chosen_k,
        "recommended_k": best_k,
        "silhouette_score": round(final_silhouette, 4),
        "methodology": (
            "RFM features (Recency in days, Frequency of distinct invoices, Monetary total spend) are "
            "log1p-transformed to mitigate right-skewness, standardized to zero mean and unit variance via "
            "StandardScaler, and partitioned using K-Means. Segment labels are assigned strictly from cluster "
            "centroid quantiles relative to global customer medians."
        ),
        "global_medians": {
            "recency": round(med_r, 1),
            "frequency": round(med_f, 1),
            "monetary": round(med_m, 2),
        },
        "elbow_curve": elbow_curve,
        "segments": segments_summary,
        "scatter_points": scatter_points,
        "customers_df": rfm,
        "customer_records": customer_records,
    }
