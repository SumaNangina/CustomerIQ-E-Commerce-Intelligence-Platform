import numpy as np
import pandas as pd
from typing import Dict, Any, List, Tuple
from sklearn.model_selection import train_test_split
from sklearn.preprocessing import StandardScaler
from sklearn.linear_model import LogisticRegression
from sklearn.ensemble import RandomForestClassifier
from sklearn.metrics import (
    precision_score,
    recall_score,
    f1_score,
    roc_auc_score,
    average_precision_score,
    confusion_matrix,
    roc_curve,
    precision_recall_curve,
)

FEATURE_COLS = [
    "recency_days",
    "frequency",
    "monetary",
    "aov",
    "avg_purchase_interval",
    "tenure_days",
    "unique_products",
    "spend_std",
    "is_single_order",
]

FEATURE_LABELS = {
    "recency_days": "Days Since Last Purchase (Recency)",
    "frequency": "Order Frequency",
    "monetary": "Total Spend (Monetary)",
    "aov": "Average Order Value",
    "avg_purchase_interval": "Avg Days Between Orders",
    "tenure_days": "Customer Tenure (Days)",
    "unique_products": "Distinct Products Purchased",
    "spend_std": "Order Spend Variability",
    "is_single_order": "Single-Order Buyer Indicator",
}


def _engineer_customer_features(obs_df: pd.DataFrame, cutoff_date: pd.Timestamp) -> pd.DataFrame:
    """
    Engineer customer behavioral features strictly up to `cutoff_date` to prevent data leakage.
    """
    orders = (
        obs_df.groupby(["CustomerID", "InvoiceNo"])
        .agg(
            order_date=("InvoiceDate", "min"),
            order_total=("TotalPrice", "sum"),
        )
        .reset_index()
        .sort_values(["CustomerID", "order_date"])
    )

    # Interpurchase interval per customer
    orders["prev_date"] = orders.groupby("CustomerID")["order_date"].shift(1)
    orders["gap_days"] = (orders["order_date"] - orders["prev_date"]).dt.days

    agg = (
        orders.groupby("CustomerID")
        .agg(
            last_purchase=("order_date", "max"),
            first_purchase=("order_date", "min"),
            frequency=("InvoiceNo", "count"),
            monetary=("order_total", "sum"),
            spend_std=("order_total", "std"),
            avg_gap=("gap_days", "mean"),
        )
        .reset_index()
    )

    prod_counts = obs_df.groupby("CustomerID")["StockCode"].nunique().rename("unique_products")
    country_mode = obs_df.groupby("CustomerID")["Country"].agg(lambda x: x.mode().iloc[0] if not x.mode().empty else "Unknown").rename("country")

    agg = agg.join(prod_counts, on="CustomerID").join(country_mode, on="CustomerID")
    agg["recency_days"] = (cutoff_date - agg["last_purchase"]).dt.days.clip(lower=0)
    agg["tenure_days"] = (cutoff_date - agg["first_purchase"]).dt.days.clip(lower=0)
    agg["aov"] = (agg["monetary"] / agg["frequency"]).round(2)
    agg["spend_std"] = agg["spend_std"].fillna(0.0).round(2)
    agg["is_single_order"] = (agg["frequency"] == 1).astype(int)

    # For single-order buyers, impute interval with observed span from first purchase to cutoff (lower-bounded)
    obs_span = max(30.0, float((cutoff_date - obs_df["InvoiceDate"].min()).days))
    agg["avg_purchase_interval"] = agg["avg_gap"].fillna(obs_span * 0.5).round(2)

    return agg


def _evaluate_model(
    name: str,
    y_true: np.ndarray,
    y_prob: np.ndarray,
    threshold: float = 0.5,
) -> Tuple[Dict[str, Any], List[Dict[str, float]], List[Dict[str, float]]]:
    y_pred = (y_prob >= threshold).astype(int)
    cm = confusion_matrix(y_true, y_pred, labels=[0, 1])
    tn, fp, fn, tp = [int(x) for x in cm.ravel()]

    precision = float(precision_score(y_true, y_pred, zero_division=0))
    recall = float(recall_score(y_true, y_pred, zero_division=0))
    f1 = float(f1_score(y_true, y_pred, zero_division=0))

    has_both_classes = len(np.unique(y_true)) > 1
    roc_auc = float(roc_auc_score(y_true, y_prob)) if has_both_classes else 0.5
    pr_auc = float(average_precision_score(y_true, y_prob)) if has_both_classes else float(np.mean(y_true))

    metrics = {
        "model": name,
        "precision": round(precision, 4),
        "recall": round(recall, 4),
        "f1_score": round(f1, 4),
        "roc_auc": round(roc_auc, 4),
        "pr_auc": round(pr_auc, 4),
        "confusion_matrix": {"tn": tn, "fp": fp, "fn": fn, "tp": tp},
    }

    roc_points: List[Dict[str, float]] = []
    pr_points: List[Dict[str, float]] = []
    if has_both_classes:
        fpr, tpr, _ = roc_curve(y_true, y_prob)
        step = max(1, len(fpr) // 40)
        for i in range(0, len(fpr), step):
            roc_points.append({"fpr": round(float(fpr[i]), 4), "tpr": round(float(tpr[i]), 4)})
        if roc_points[-1]["fpr"] != 1.0:
            roc_points.append({"fpr": 1.0, "tpr": 1.0})

        prec_arr, rec_arr, _ = precision_recall_curve(y_true, y_prob)
        step_pr = max(1, len(prec_arr) // 40)
        for i in range(0, len(prec_arr), step_pr):
            pr_points.append({"recall": round(float(rec_arr[i]), 4), "precision": round(float(prec_arr[i]), 4)})

    return metrics, roc_points, pr_points


def run_churn_prediction(
    df: pd.DataFrame,
    inactivity_threshold_days: int = 90,
) -> Dict[str, Any]:
    """
    Time-aware Customer Churn Risk Prediction Pipeline:
    1. Split timeline into Observation Window [min_date, cutoff] and Target Window (cutoff, max_date],
       where cutoff = max_date - inactivity_threshold_days.
    2. Customers active in the observation window are labeled 1 (inactive/at-risk in target window) if they
       made zero purchases in (cutoff, max_date], and 0 otherwise.
    3. Train Logistic Regression, Random Forest, and XGBoost with class-imbalance weighting on a stratified
       validation split.
    4. Compute SHAP feature attributions for global importance and per-customer elevated-risk explanations.
    5. Score all customers as of max_date to surface Elevated Predicted Churn Risk (never claiming
       already-churned certainty).
    """
    if df.empty:
        raise ValueError("Cannot run churn prediction on an empty dataset.")

    import shap
    from xgboost import XGBClassifier

    min_date = df["InvoiceDate"].min()
    max_date = df["InvoiceDate"].max()
    total_span_days = int((max_date - min_date).days)

    if total_span_days < 45:
        raise ValueError("At least 45 days of transaction history is required for time-aware churn modeling.")

    # Ensure cutoff leaves at least 30 days in observation window
    effective_threshold = min(inactivity_threshold_days, max(20, total_span_days - 30))
    cutoff_date = max_date - pd.Timedelta(days=effective_threshold)

    obs_df = df.loc[df["InvoiceDate"] <= cutoff_date].copy()
    target_df = df.loc[df["InvoiceDate"] > cutoff_date].copy()

    if obs_df["CustomerID"].nunique() < 20:
        raise ValueError("Insufficient customers in observation window for reliable churn modeling.")

    obs_features = _engineer_customer_features(obs_df, cutoff_date)
    retained_customers = set(target_df["CustomerID"].unique())
    obs_features["churn_target"] = (~obs_features["CustomerID"].isin(retained_customers)).astype(int)

    X = obs_features[FEATURE_COLS].values
    y = obs_features["churn_target"].values

    if len(np.unique(y)) < 2:
        raise ValueError(
            "Target window contains only one class (all retained or all inactive). "
            "Try adjusting the inactivity threshold."
        )

    X_train, X_val, y_train, y_val = train_test_split(
        X, y, test_size=0.25, random_state=42, stratify=y
    )

    pos_count = int((y_train == 1).sum())
    neg_count = int((y_train == 0).sum())
    scale_pos_weight = float(neg_count / max(pos_count, 1))

    # 1. Logistic Regression (standardized + class_weight='balanced')
    scaler = StandardScaler()
    X_train_sc = scaler.fit_transform(X_train)
    X_val_sc = scaler.transform(X_val)
    lr_model = LogisticRegression(class_weight="balanced", max_iter=1000, random_state=42)
    lr_model.fit(X_train_sc, y_train)
    lr_probs = lr_model.predict_proba(X_val_sc)[:, 1]

    # 2. Random Forest (class_weight='balanced')
    rf_model = RandomForestClassifier(
        n_estimators=150,
        max_depth=6,
        min_samples_leaf=4,
        class_weight="balanced",
        random_state=42,
        n_jobs=-1,
    )
    rf_model.fit(X_train, y_train)
    rf_probs = rf_model.predict_proba(X_val)[:, 1]

    # 3. XGBoost (scale_pos_weight)
    xgb_model = XGBClassifier(
        n_estimators=150,
        max_depth=4,
        learning_rate=0.06,
        subsample=0.85,
        colsample_bytree=0.85,
        scale_pos_weight=scale_pos_weight,
        eval_metric="logloss",
        random_state=42,
    )
    xgb_model.fit(X_train, y_train)
    xgb_probs = xgb_model.predict_proba(X_val)[:, 1]

    # Evaluate all three models
    models_eval = []
    roc_curves = {}
    pr_curves = {}
    trained_registry = {
        "Logistic Regression": (lr_model, lr_probs, True),
        "Random Forest": (rf_model, rf_probs, False),
        "XGBoost": (xgb_model, xgb_probs, False),
    }

    for model_name, (_, probs, _) in trained_registry.items():
        m, roc_pts, pr_pts = _evaluate_model(model_name, y_val, probs)
        models_eval.append(m)
        roc_curves[model_name] = roc_pts
        pr_curves[model_name] = pr_pts

    best_eval = max(models_eval, key=lambda m: (m["roc_auc"], m["f1_score"]))
    best_model_name = best_eval["model"]

    # Score full current customer base as of max_date + 1 day using best model (or XGBoost for tree SHAP)
    current_ref = max_date + pd.Timedelta(days=1)
    current_features = _engineer_customer_features(df, current_ref)
    X_current = current_features[FEATURE_COLS].values

    if best_model_name == "Logistic Regression":
        X_curr_sc = scaler.transform(X_current)
        risk_probs = lr_model.predict_proba(X_curr_sc)[:, 1]
        explainer = shap.LinearExplainer(lr_model, X_train_sc)
        shap_vals = explainer.shap_values(X_curr_sc)
    elif best_model_name == "Random Forest":
        risk_probs = rf_model.predict_proba(X_current)[:, 1]
        explainer = shap.TreeExplainer(rf_model)
        sv = explainer.shap_values(X_current)
        shap_vals = sv[1] if isinstance(sv, list) else (sv[:, :, 1] if sv.ndim == 3 else sv)
    else:
        risk_probs = xgb_model.predict_proba(X_current)[:, 1]
        explainer = shap.TreeExplainer(xgb_model)
        shap_vals = explainer.shap_values(X_current)

    shap_vals = np.asarray(shap_vals, dtype=float)
    if shap_vals.ndim == 3:
        shap_vals = shap_vals[:, :, 1]

    # Global SHAP importance
    mean_abs_shap = np.abs(shap_vals).mean(axis=0)
    shap_importance = sorted(
        [
            {
                "feature": FEATURE_COLS[i],
                "label": FEATURE_LABELS[FEATURE_COLS[i]],
                "mean_abs_shap": round(float(mean_abs_shap[i]), 4),
                "mean_signed_shap": round(float(shap_vals[:, i].mean()), 4),
            }
            for i in range(len(FEATURE_COLS))
        ],
        key=lambda x: x["mean_abs_shap"],
        reverse=True,
    )

    current_features["churn_risk_prob"] = np.round(risk_probs, 4)

    def _risk_tier(p: float) -> str:
        if p >= 0.70:
            return "Elevated Risk (High)"
        if p >= 0.45:
            return "Moderate Risk"
        return "Low Risk"

    current_features["risk_tier"] = [ _risk_tier(float(p)) for p in risk_probs ]

    # Build top risk explanations per customer
    customer_risks: List[Dict[str, Any]] = []
    for idx, row in current_features.iterrows():
        sv_row = shap_vals[idx]
        top_idx = np.argsort(np.abs(sv_row))[::-1][:3]
        drivers = []
        for fi in top_idx:
            fname = FEATURE_COLS[fi]
            fval = float(row[fname])
            sval = float(sv_row[fi])
            direction = "increases risk" if sval > 0 else "reduces risk"
            drivers.append(f"{FEATURE_LABELS[fname]}={fval:.1f} ({direction}, SHAP {sval:+.3f})")

        customer_risks.append({
            "customer_id": str(row["CustomerID"]),
            "country": str(row["country"]),
            "recency_days": int(row["recency_days"]),
            "frequency": int(row["frequency"]),
            "monetary": round(float(row["monetary"]), 2),
            "aov": float(row["aov"]),
            "avg_purchase_interval": float(row["avg_purchase_interval"]),
            "churn_risk_probability": float(row["churn_risk_prob"]),
            "risk_tier": str(row["risk_tier"]),
            "top_drivers": drivers,
        })

    customer_risks.sort(key=lambda r: r["churn_risk_probability"], reverse=True)

    elevated_count = sum(1 for r in customer_risks if r["churn_risk_probability"] >= 0.70)
    moderate_count = sum(1 for r in customer_risks if 0.45 <= r["churn_risk_probability"] < 0.70)
    low_count = sum(1 for r in customer_risks if r["churn_risk_probability"] < 0.45)

    return {
        "methodology": (
            f"Time-aware validation split: behavioral features are engineered exclusively from transactions "
            f"up to {cutoff_date.strftime('%Y-%m-%d')} (observation window), and target inactivity labels are "
            f"evaluated over the subsequent {effective_threshold}-day window ending {max_date.strftime('%Y-%m-%d')}. "
            f"Class imbalance is handled via balanced class weights / scale_pos_weight={scale_pos_weight:.2f}. "
            f"Scores represent predicted probability of future inactivity (Elevated Predicted Churn Risk), not confirmed churn."
        ),
        "config": {
            "requested_threshold_days": inactivity_threshold_days,
            "effective_threshold_days": effective_threshold,
            "cutoff_date": cutoff_date.strftime("%Y-%m-%d"),
            "max_date": max_date.strftime("%Y-%m-%d"),
            "observation_customers": int(len(obs_features)),
            "positive_inactivity_rate_pct": round(100.0 * float(y.mean()), 2),
            "best_model": best_model_name,
        },
        "risk_summary": {
            "total_scored_customers": len(customer_risks),
            "elevated_risk_count": elevated_count,
            "moderate_risk_count": moderate_count,
            "low_risk_count": low_count,
            "avg_predicted_risk_pct": round(100.0 * float(np.mean(risk_probs)), 2),
        },
        "models_comparison": models_eval,
        "roc_curves": roc_curves,
        "pr_curves": pr_curves,
        "shap_global_importance": shap_importance,
        "at_risk_customers": customer_risks[:200],
        "all_customer_risks": customer_risks,
    }
