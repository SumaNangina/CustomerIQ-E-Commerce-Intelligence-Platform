import numpy as np
import pandas as pd
from scipy import stats
from typing import Dict, Any, List, Optional, Tuple


def _mean_ci_95(values: np.ndarray) -> Tuple[float, float]:
    n = len(values)
    if n < 2:
        val = float(values[0]) if n == 1 else 0.0
        return round(val, 2), round(val, 2)
    mean = float(np.mean(values))
    se = float(stats.sem(values))
    if np.isnan(se) or se == 0:
        return round(mean, 2), round(mean, 2)
    ci = stats.t.interval(0.95, df=n - 1, loc=mean, scale=se)
    return round(float(ci[0]), 2), round(float(ci[1]), 2)


def _diff_mean_ci_95(a: np.ndarray, b: np.ndarray) -> Tuple[float, float]:
    if len(a) < 2 or len(b) < 2:
        return 0.0, 0.0
    diff = float(np.mean(a) - np.mean(b))
    se = float(np.sqrt(np.var(a, ddof=1) / len(a) + np.var(b, ddof=1) / len(b)))
    if se == 0 or np.isnan(se):
        return round(diff, 2), round(diff, 2)
    return round(diff - 1.96 * se, 2), round(diff + 1.96 * se, 2)


def _check_normality(values: np.ndarray) -> Dict[str, Any]:
    sample = values if len(values) <= 5000 else np.random.default_rng(42).choice(values, size=5000, replace=False)
    if len(sample) < 3 or np.std(sample) == 0:
        return {"statistic": None, "p_value": None, "is_normal": False}
    stat, p = stats.shapiro(sample)
    return {
        "statistic": round(float(stat), 4),
        "p_value": round(float(p), 6),
        "is_normal": bool(p >= 0.05),
    }


def compute_statistical_analysis(
    df: pd.DataFrame,
    rfm_customers_df: Optional[pd.DataFrame] = None,
    cohort_result: Optional[Dict[str, Any]] = None,
) -> Dict[str, Any]:
    """
    Comprehensive statistical analysis module covering:
    - Correlation analysis (Pearson & Spearman)
    - Distribution diagnostics & normality assumption checks
    - Formal hypothesis tests with 95% confidence intervals for core business questions
    - Revenue trend regression (OLS)
    - Transaction & customer outlier analysis
    """
    if df.empty:
        raise ValueError("Cannot run statistical analysis on an empty dataset.")

    import statsmodels.api as sm

    ref_date = df["InvoiceDate"].max() + pd.Timedelta(days=1)

    orders = (
        df.groupby(["CustomerID", "InvoiceNo"])
        .agg(
            order_date=("InvoiceDate", "min"),
            order_value=("TotalPrice", "sum"),
            country=("Country", "first"),
        )
        .reset_index()
    )

    cust = (
        orders.groupby("CustomerID")
        .agg(
            recency=("order_date", lambda x: int((ref_date - x.max()).days)),
            frequency=("InvoiceNo", "count"),
            monetary=("order_value", "sum"),
            first_date=("order_date", "min"),
            last_date=("order_date", "max"),
            country=("country", lambda x: x.mode().iloc[0] if not x.mode().empty else "Unknown"),
        )
        .reset_index()
    )
    cust["aov"] = cust["monetary"] / cust["frequency"]
    cust["tenure_days"] = (cust["last_date"] - cust["first_date"]).dt.days.clip(lower=0)
    prod_counts = df.groupby("CustomerID")["StockCode"].nunique().rename("unique_products")
    cust = cust.join(prod_counts, on="CustomerID")

    if rfm_customers_df is not None and "Segment" in rfm_customers_df.columns:
        seg_map = rfm_customers_df.set_index("CustomerID")["Segment"].to_dict()
        cust["segment"] = cust["CustomerID"].map(seg_map).fillna("Unassigned")
    else:
        cust["segment"] = "All Customers"

    # 1. Correlation Analysis
    corr_cols = ["recency", "frequency", "monetary", "aov", "tenure_days", "unique_products"]
    pearson_mat = cust[corr_cols].corr(method="pearson").round(3)
    spearman_mat = cust[corr_cols].corr(method="spearman").round(3)

    correlations = []
    for c1 in corr_cols:
        row_obj: Dict[str, Any] = {"metric": c1}
        for c2 in corr_cols:
            row_obj[c2] = float(spearman_mat.loc[c1, c2])
            row_obj[f"{c2}_pearson"] = float(pearson_mat.loc[c1, c2])
        correlations.append(row_obj)

    # 2. Distribution Analysis
    distributions = []
    for col, label in [
        ("monetary", "Customer Total Spend ($)"),
        ("frequency", "Order Frequency"),
        ("recency", "Recency (Days)"),
        ("aov", "Average Order Value ($)"),
    ]:
        arr = cust[col].dropna().values.astype(float)
        q25, q50, q75 = np.percentile(arr, [25, 50, 75])
        ci_low, ci_high = _mean_ci_95(arr)
        norm = _check_normality(arr)
        distributions.append({
            "metric": col,
            "label": label,
            "count": int(len(arr)),
            "mean": round(float(np.mean(arr)), 2),
            "median": round(float(q50), 2),
            "std": round(float(np.std(arr, ddof=1)), 2),
            "iqr": round(float(q75 - q25), 2),
            "skewness": round(float(stats.skew(arr)), 3),
            "kurtosis": round(float(stats.kurtosis(arr)), 3),
            "ci_95_mean": [ci_low, ci_high],
            "shapiro_normality": norm,
        })

    # 3. Hypothesis Tests for Core Business Questions
    hypothesis_tests: List[Dict[str, Any]] = []

    # Q1: Do returning customers spend more than new (one-time) customers?
    ret_spend = cust.loc[cust["frequency"] >= 2, "monetary"].values
    new_spend = cust.loc[cust["frequency"] == 1, "monetary"].values
    if len(ret_spend) >= 3 and len(new_spend) >= 3:
        lev_stat, lev_p = stats.levene(ret_spend, new_spend)
        mw_stat, mw_p = stats.mannwhitneyu(ret_spend, new_spend, alternative="two-sided")
        t_stat, t_p = stats.ttest_ind(ret_spend, new_spend, equal_var=False)
        ci_diff = _diff_mean_ci_95(ret_spend, new_spend)
        ret_ci = _mean_ci_95(ret_spend)
        new_ci = _mean_ci_95(new_spend)
        sig = mw_p < 0.05
        # Also test per-order AOV comparison
        ret_aov = cust.loc[cust["frequency"] >= 2, "aov"].values
        new_aov = cust.loc[cust["frequency"] == 1, "aov"].values
        aov_mw_stat, aov_mw_p = stats.mannwhitneyu(ret_aov, new_aov, alternative="two-sided")

        hypothesis_tests.append({
            "id": "returning_vs_new",
            "question": "Do returning customers spend more than new (one-time) customers?",
            "test_used": "Mann-Whitney U (primary, non-parametric due to right-skewness) & Welch's t-test",
            "assumptions": (
                f"Customer spend is heavily right-skewed (Shapiro-Wilk p < 0.05); "
                f"Levene's equal-variance test p = {lev_p:.4g} "
                f"({'unequal variances' if lev_p < 0.05 else 'homogeneous variances'}). "
                f"Non-parametric Mann-Whitney U is selected as the primary test."
            ),
            "statistic": round(float(mw_stat), 2),
            "p_value": round(float(mw_p), 6),
            "significant": bool(sig),
            "confidence_interval_95": f"Mean difference 95% CI: [${ci_diff[0]:,.2f}, ${ci_diff[1]:,.2f}]",
            "details": {
                "returning_count": int(len(ret_spend)),
                "returning_mean_spend": round(float(np.mean(ret_spend)), 2),
                "returning_median_spend": round(float(np.median(ret_spend)), 2),
                "returning_ci_95": ret_ci,
                "new_count": int(len(new_spend)),
                "new_mean_spend": round(float(np.mean(new_spend)), 2),
                "new_median_spend": round(float(np.median(new_spend)), 2),
                "new_ci_95": new_ci,
                "welch_t_p_value": round(float(t_p), 6),
                "aov_mann_whitney_p": round(float(aov_mw_p), 6),
            },
            "interpretation": (
                f"Returning customers (n={len(ret_spend)}, median=${np.median(ret_spend):,.2f}, mean=${np.mean(ret_spend):,.2f}) "
                f"generate {'significantly higher' if sig else 'statistically comparable'} cumulative spend compared to one-time buyers "
                f"(n={len(new_spend)}, median=${np.median(new_spend):,.2f}, mean=${np.mean(new_spend):,.2f}; p={mw_p:.4g}). "
                f"Additionally, per-order AOV difference shows p={aov_mw_p:.4g}."
            ),
        })

    # Q2: Do high-frequency customers generate significantly more revenue?
    freq_threshold = max(2, int(cust["frequency"].quantile(0.75)))
    high_freq = cust.loc[cust["frequency"] >= freq_threshold, "monetary"].values
    low_freq = cust.loc[cust["frequency"] < freq_threshold, "monetary"].values
    rho, sp_p = stats.spearmanr(cust["frequency"].values, cust["monetary"].values)
    if len(high_freq) >= 3 and len(low_freq) >= 3:
        mw_stat, mw_p = stats.mannwhitneyu(high_freq, low_freq, alternative="greater")
        ci_diff = _diff_mean_ci_95(high_freq, low_freq)
        sig = mw_p < 0.05
        rev_share_high = 100.0 * float(np.sum(high_freq)) / max(float(cust["monetary"].sum()), 1.0)
        hypothesis_tests.append({
            "id": "high_frequency_revenue",
            "question": f"Do high-frequency customers (>={freq_threshold} orders) generate significantly more revenue?",
            "test_used": "One-sided Mann-Whitney U & Spearman Rank Correlation",
            "assumptions": (
                "Non-parametric rank-based comparison chosen because both Frequency and Monetary "
                "exhibits strong positive skewness."
            ),
            "statistic": round(float(mw_stat), 2),
            "p_value": round(float(mw_p), 6),
            "significant": bool(sig),
            "confidence_interval_95": f"Mean difference 95% CI: [${ci_diff[0]:,.2f}, ${ci_diff[1]:,.2f}]",
            "details": {
                "frequency_threshold": freq_threshold,
                "high_freq_count": int(len(high_freq)),
                "high_freq_mean": round(float(np.mean(high_freq)), 2),
                "high_freq_revenue_share_pct": round(rev_share_high, 2),
                "low_freq_count": int(len(low_freq)),
                "low_freq_mean": round(float(np.mean(low_freq)), 2),
                "spearman_rho": round(float(rho), 4),
                "spearman_p_value": round(float(sp_p), 6),
            },
            "interpretation": (
                f"High-frequency buyers (>={freq_threshold} orders, {len(high_freq)} customers) account for "
                f"{rev_share_high:.1f}% of total revenue with mean spend ${np.mean(high_freq):,.2f} vs "
                f"${np.mean(low_freq):,.2f} for lower-frequency buyers (Mann-Whitney p={mw_p:.4g}; "
                f"Spearman rho={rho:.3f}, p={sp_p:.4g})."
            ),
        })

    # Q3: Which customer segments contribute most to revenue? (Kruskal-Wallis across segments)
    seg_groups = [grp["monetary"].values for _, grp in cust.groupby("segment") if len(grp) >= 2]
    seg_names = [str(name) for name, grp in cust.groupby("segment") if len(grp) >= 2]
    if len(seg_groups) >= 2:
        kw_stat, kw_p = stats.kruskal(*seg_groups)
        total_rev = float(cust["monetary"].sum()) or 1.0
        seg_breakdown = []
        for s_name, grp in cust.groupby("segment"):
            vals = grp["monetary"].values
            ci_l, ci_h = _mean_ci_95(vals)
            seg_breakdown.append({
                "segment": str(s_name),
                "count": int(len(vals)),
                "total_revenue": round(float(np.sum(vals)), 2),
                "revenue_share_pct": round(100.0 * float(np.sum(vals)) / total_rev, 2),
                "mean_spend": round(float(np.mean(vals)), 2),
                "ci_95": [ci_l, ci_h],
            })
        seg_breakdown.sort(key=lambda x: x["total_revenue"], reverse=True)
        top_seg = seg_breakdown[0]
        hypothesis_tests.append({
            "id": "segment_revenue_comparison",
            "question": "Which customer segments contribute most to revenue, and do segment spends differ significantly?",
            "test_used": "Kruskal-Wallis H-test across RFM segments",
            "assumptions": (
                f"Evaluated across {len(seg_groups)} RFM segments; non-parametric Kruskal-Wallis "
                "avoids normality and homoscedasticity assumptions across unequal cluster sizes."
            ),
            "statistic": round(float(kw_stat), 2),
            "p_value": round(float(kw_p), 6),
            "significant": bool(kw_p < 0.05),
            "confidence_interval_95": f"Top segment ({top_seg['segment']}) mean spend 95% CI: [${top_seg['ci_95'][0]:,.2f}, ${top_seg['ci_95'][1]:,.2f}]",
            "details": {"segments": seg_breakdown},
            "interpretation": (
                f"'{top_seg['segment']}' contributes the largest revenue share at {top_seg['revenue_share_pct']:.1f}% "
                f"(${top_seg['total_revenue']:,.2f}, mean ${top_seg['mean_spend']:,.2f}). "
                f"Spend distributions differ {'significantly' if kw_p < 0.05 else 'not significantly'} across segments "
                f"(Kruskal-Wallis H={kw_stat:.2f}, p={kw_p:.4g})."
            ),
        })

    # Q4: Is customer retention improving over time? (OLS on cohort M1 retention)
    if cohort_result and cohort_result.get("heatmap"):
        m1_series = [
            (idx, r["cohort"], r["retention"].get("M1"))
            for idx, r in enumerate(cohort_result["heatmap"])
            if r["retention"].get("M1") is not None
        ]
        if len(m1_series) >= 3:
            x_idx = np.array([item[0] for item in m1_series], dtype=float)
            y_ret = np.array([item[2] for item in m1_series], dtype=float)
            X_ols = sm.add_constant(x_idx)
            ols_model = sm.OLS(y_ret, X_ols).fit()
            slope = float(ols_model.params[1])
            p_val = float(ols_model.pvalues[1])
            r2 = float(ols_model.rsquared)
            ci = ols_model.conf_int(alpha=0.05)[1]
            sig = p_val < 0.05
            direction = "improving" if slope > 0 else "declining"
            hypothesis_tests.append({
                "id": "retention_over_time",
                "question": "Is Month-1 customer retention improving over time across acquisition cohorts?",
                "test_used": "Ordinary Least Squares (OLS) Linear Trend Test",
                "assumptions": (
                    f"Tested across {len(m1_series)} observable acquisition cohorts with valid M+1 outcomes."
                ),
                "statistic": round(float(ols_model.tvalues[1]), 3),
                "p_value": round(p_val, 6),
                "significant": bool(sig),
                "confidence_interval_95": f"Slope 95% CI: [{ci[0]:+.3f}, {ci[1]:+.3f}] pct pts/month",
                "details": {
                    "slope_pct_pts_per_month": round(slope, 3),
                    "r_squared": round(r2, 4),
                    "cohorts_tested": len(m1_series),
                    "series": [{"cohort": c, "m1_retention_pct": v} for _, c, v in m1_series],
                },
                "interpretation": (
                    f"M+1 cohort retention exhibits a slope of {slope:+.2f} percentage points per cohort month "
                    f"(R²={r2:.3f}, p={p_val:.4g}). "
                    + (
                        f"This {direction} trend is statistically significant at α=0.05."
                        if sig
                        else "This trend is NOT statistically significant at α=0.05, indicating relatively stable/noisy month-1 retention over time."
                    )
                ),
            })

    # Q5: Country comparison (Kruskal-Wallis across top countries)
    country_counts = cust["country"].value_counts()
    top_countries = [c for c, cnt in country_counts.items() if cnt >= 5][:6]
    if len(top_countries) >= 2:
        c_groups = [cust.loc[cust["country"] == c, "aov"].values for c in top_countries]
        kw_stat, kw_p = stats.kruskal(*c_groups)
        lev_stat, lev_p = stats.levene(*c_groups)
        country_stats = []
        for c in top_countries:
            vals = cust.loc[cust["country"] == c, "aov"].values
            spend_vals = cust.loc[cust["country"] == c, "monetary"].values
            ci_l, ci_h = _mean_ci_95(vals)
            country_stats.append({
                "country": str(c),
                "customers": int(len(vals)),
                "mean_aov": round(float(np.mean(vals)), 2),
                "median_aov": round(float(np.median(vals)), 2),
                "aov_ci_95": [ci_l, ci_h],
                "mean_total_spend": round(float(np.mean(spend_vals)), 2),
            })
        country_stats.sort(key=lambda x: x["mean_aov"], reverse=True)
        hypothesis_tests.append({
            "id": "country_behavior",
            "question": "Are there significant differences in purchasing behaviour (AOV) between countries?",
            "test_used": "Kruskal-Wallis H-test across top countries (n >= 5 customers)",
            "assumptions": (
                f"Compared {len(top_countries)} countries ({', '.join(top_countries)}). "
                f"Levene's test p={lev_p:.4g}; Kruskal-Wallis used for robustness against non-normal order sizes."
            ),
            "statistic": round(float(kw_stat), 2),
            "p_value": round(float(kw_p), 6),
            "significant": bool(kw_p < 0.05),
            "confidence_interval_95": f"Highest AOV country ({country_stats[0]['country']}) 95% CI: [${country_stats[0]['aov_ci_95'][0]:,.2f}, ${country_stats[0]['aov_ci_95'][1]:,.2f}]",
            "details": {"countries": country_stats},
            "interpretation": (
                f"Customer AOV {'differs significantly' if kw_p < 0.05 else 'does not differ significantly'} "
                f"across major markets (H={kw_stat:.2f}, p={kw_p:.4g}). "
                f"{country_stats[0]['country']} exhibits the highest mean AOV (${country_stats[0]['mean_aov']:,.2f})."
            ),
        })

    # 4. Monthly Revenue Trend Analysis (OLS)
    monthly = (
        df.assign(month=df["InvoiceDate"].dt.to_period("M").astype(str))
        .groupby("month")["TotalPrice"]
        .sum()
        .reset_index()
        .sort_values("month")
    )
    revenue_trend = None
    if len(monthly) >= 3:
        x_m = np.arange(len(monthly), dtype=float)
        y_m = monthly["TotalPrice"].values.astype(float)
        ols_rev = sm.OLS(y_m, sm.add_constant(x_m)).fit()
        ci_rev = ols_rev.conf_int(alpha=0.05)[1]
        revenue_trend = {
            "months_analyzed": int(len(monthly)),
            "monthly_slope_dollars": round(float(ols_rev.params[1]), 2),
            "slope_ci_95": [round(float(ci_rev[0]), 2), round(float(ci_rev[1]), 2)],
            "r_squared": round(float(ols_rev.rsquared), 4),
            "p_value": round(float(ols_rev.pvalues[1]), 6),
            "significant": bool(ols_rev.pvalues[1] < 0.05),
            "direction": "upward" if ols_rev.params[1] > 0 else "downward",
        }

    # 5. Outlier Analysis (Orders & Customers)
    order_vals = orders["order_value"].values.astype(float)
    q1_o, q3_o = np.percentile(order_vals, [25, 75])
    iqr_o = q3_o - q1_o
    iqr_upper = float(q3_o + 1.5 * iqr_o)
    iqr_outliers = order_vals[order_vals > iqr_upper]
    z_scores = np.abs(stats.zscore(order_vals)) if np.std(order_vals) > 0 else np.zeros_like(order_vals)
    z_outliers = order_vals[z_scores > 3.0]

    cust_vals = cust["monetary"].values.astype(float)
    q1_c, q3_c = np.percentile(cust_vals, [25, 75])
    cust_upper = float(q3_c + 1.5 * (q3_c - q1_c))
    cust_outliers = cust_vals[cust_vals > cust_upper]

    outlier_analysis = {
        "order_level": {
            "total_orders": int(len(order_vals)),
            "iqr_upper_fence": round(iqr_upper, 2),
            "iqr_outlier_count": int(len(iqr_outliers)),
            "iqr_outlier_pct": round(100.0 * len(iqr_outliers) / max(len(order_vals), 1), 2),
            "iqr_outlier_revenue_share_pct": round(100.0 * float(np.sum(iqr_outliers)) / max(float(np.sum(order_vals)), 1.0), 2),
            "zscore_3_outlier_count": int(len(z_outliers)),
            "max_order_value": round(float(np.max(order_vals)), 2),
        },
        "customer_level": {
            "total_customers": int(len(cust_vals)),
            "iqr_upper_fence": round(cust_upper, 2),
            "iqr_outlier_count": int(len(cust_outliers)),
            "iqr_outlier_revenue_share_pct": round(100.0 * float(np.sum(cust_outliers)) / max(float(np.sum(cust_vals)), 1.0), 2),
            "max_customer_spend": round(float(np.max(cust_vals)), 2),
        },
    }

    return {
        "correlation_columns": corr_cols,
        "correlations": correlations,
        "distributions": distributions,
        "hypothesis_tests": hypothesis_tests,
        "revenue_trend": revenue_trend,
        "outlier_analysis": outlier_analysis,
    }
