export interface CleaningSummary {
  raw_rows: number;
  cleaned_rows: number;
  removed_rows: number;
  invalid_dates_removed: number;
  missing_customer_id_removed: number;
  missing_description_filled: number;
  duplicate_rows_removed: number;
  cancellation_rows_removed: number;
  cancellation_gross_value: number;
  zero_or_negative_price_removed: number;
  extreme_outliers_detected: number;
  outlier_upper_fence: number;
  unique_customers: number;
  unique_invoices: number;
  unique_products: number;
  date_range: { start: string | null; end: string | null };
}

export interface DatasetMetadata {
  id: number;
  name: string;
  is_demo: boolean;
  source_type: string;
  raw_rows: number;
  cleaned_rows: number;
  uploaded_at: string | null;
  cleaning_summary: CleaningSummary;
}

export interface DataStatusResponse {
  metadata: DatasetMetadata;
  filter_options: {
    countries: string[];
    products: string[];
    min_date: string | null;
    max_date: string | null;
  };
}

export interface OverviewResponse {
  is_demo: boolean;
  empty: boolean;
  kpis: {
    total_revenue: number;
    total_orders: number;
    unique_customers: number;
    average_order_value: number;
    retention_rate_pct: number;
    estimated_clv: number;
  };
  monthly_revenue: { month: string; revenue: number; orders: number; customers: number }[];
  daily_patterns: { day: string; full_day: string; revenue: number; orders: number }[];
  top_products: { stock_code: string; description: string; revenue: number; units_sold: number; orders: number }[];
  revenue_by_country: { country: string; revenue: number; orders: number; customers: number; share_pct: number }[];
  new_vs_returning: { month: string; new_customers: number; returning_customers: number }[];
  purchase_frequency_distribution: { bucket: string; customers: number }[];
  revenue_by_segment: { segment: string; revenue: number; customers: number; share_pct: number }[];
}

export interface RfmSegment {
  cluster_id: number;
  segment: string;
  rationale: string;
  customer_count: number;
  customer_share_pct: number;
  total_revenue: number;
  revenue_share_pct: number;
  avg_recency: number;
  median_recency: number;
  avg_frequency: number;
  median_frequency: number;
  avg_monetary: number;
  median_monetary: number;
}

export interface RfmResponse {
  is_demo: boolean;
  chosen_k: number;
  recommended_k: number;
  silhouette_score: number;
  methodology: string;
  global_medians: { recency: number; frequency: number; monetary: number };
  elbow_curve: { k: number; inertia: number; silhouette_score: number }[];
  segments: RfmSegment[];
  scatter_points: { customer_id: string; recency: number; frequency: number; monetary: number; segment: string; country: string }[];
  customer_records: {
    customer_id: string;
    recency: number;
    frequency: number;
    monetary: number;
    aov: number;
    segment: string;
    country: string;
    first_purchase: string;
    last_purchase: string;
  }[];
}

export interface CohortResponse {
  is_demo: boolean;
  methodology: string;
  total_cohorts: number;
  max_month_offset: number;
  overall_repeat_purchase_rate_pct: number;
  m1_avg_retention_pct: number;
  largest_drop_off: { transition: string; from_pct: number; to_pct: number; drop_pct_points: number } | null;
  period_comparison: {
    early_cohorts_range: string;
    recent_cohorts_range: string;
    early_m1_retention_pct: number;
    recent_m1_retention_pct: number;
    delta_pct_points: number;
  } | null;
  avg_retention_curve: { month_offset: number; label: string; avg_retention_pct: number; cohorts_observed: number }[];
  drop_offs: { transition: string; from_pct: number; to_pct: number; drop_pct_points: number }[];
  heatmap: {
    cohort: string;
    cohort_size: number;
    repeat_purchase_rate_pct: number;
    retention: Record<string, number | null>;
  }[];
}

export interface ClvResponse {
  is_demo: boolean;
  methodology: string;
  horizon_months: number;
  summary: {
    total_customers: number;
    total_historical_clv: number;
    total_predicted_clv_12m: number;
    avg_historical_clv: number;
    avg_predicted_clv_12m: number;
    median_predicted_clv_12m: number;
    avg_lifespan_days: number;
    avg_purchase_frequency: number;
    global_aov: number;
    top_20_pct_historical_share: number;
    top_20_pct_predicted_share: number;
  };
  distribution: { bucket: string; customer_count: number }[];
  clv_by_segment: {
    segment: string;
    customer_count: number;
    avg_historical_clv: number;
    avg_predicted_clv: number;
    total_historical_clv: number;
    total_predicted_clv: number;
    avg_p_alive: number;
    avg_lifespan_days: number;
  }[];
  pareto_concentration: { top_pct_customers: number; historical_revenue_share_pct: number; predicted_clv_share_pct: number }[];
  top_customers: {
    customer_id: string;
    country: string;
    segment: string;
    frequency: number;
    aov: number;
    lifespan_days: number;
    recency_days: number;
    p_alive: number;
    historical_clv: number;
    predicted_clv_12m: number;
    total_estimated_clv: number;
  }[];
}

export interface ChurnModelMetrics {
  model: string;
  precision: number;
  recall: number;
  f1_score: number;
  roc_auc: number;
  pr_auc: number;
  confusion_matrix: { tn: number; fp: number; fn: number; tp: number };
}

export interface ChurnResponse {
  is_demo: boolean;
  methodology: string;
  config: {
    requested_threshold_days: number;
    effective_threshold_days: number;
    cutoff_date: string;
    max_date: string;
    observation_customers: number;
    positive_inactivity_rate_pct: number;
    best_model: string;
  };
  risk_summary: {
    total_scored_customers: number;
    elevated_risk_count: number;
    moderate_risk_count: number;
    low_risk_count: number;
    avg_predicted_risk_pct: number;
  };
  models_comparison: ChurnModelMetrics[];
  roc_curves: Record<string, { fpr: number; tpr: number }[]>;
  pr_curves: Record<string, { recall: number; precision: number }[]>;
  shap_global_importance: {
    feature: string;
    label: string;
    mean_abs_shap: number;
    mean_signed_shap: number;
  }[];
  at_risk_customers: {
    customer_id: string;
    country: string;
    recency_days: number;
    frequency: number;
    monetary: number;
    aov: number;
    avg_purchase_interval: number;
    churn_risk_probability: number;
    risk_tier: string;
    top_drivers: string[];
  }[];
}

export interface StatsResponse {
  is_demo: boolean;
  correlation_columns: string[];
  correlations: Record<string, string | number>[];
  distributions: {
    metric: string;
    label: string;
    count: number;
    mean: number;
    median: number;
    std: number;
    iqr: number;
    skewness: number;
    kurtosis: number;
    ci_95_mean: [number, number];
    shapiro_normality: { statistic: number | null; p_value: number | null; is_normal: boolean };
  }[];
  hypothesis_tests: {
    id: string;
    question: string;
    test_used: string;
    assumptions: string;
    statistic: number;
    p_value: number;
    significant: boolean;
    confidence_interval_95: string;
    details: Record<string, any>;
    interpretation: string;
  }[];
  revenue_trend: {
    months_analyzed: number;
    monthly_slope_dollars: number;
    slope_ci_95: [number, number];
    r_squared: number;
    p_value: number;
    significant: boolean;
    direction: string;
  } | null;
  outlier_analysis: {
    order_level: {
      total_orders: number;
      iqr_upper_fence: number;
      iqr_outlier_count: number;
      iqr_outlier_pct: number;
      iqr_outlier_revenue_share_pct: number;
      zscore_3_outlier_count: number;
      max_order_value: number;
    };
    customer_level: {
      total_customers: number;
      iqr_upper_fence: number;
      iqr_outlier_count: number;
      iqr_outlier_revenue_share_pct: number;
      max_customer_spend: number;
    };
  };
}
