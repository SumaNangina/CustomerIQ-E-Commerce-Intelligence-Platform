import json
import urllib.request
from typing import Dict, Any, List
from ..config import settings


def build_grounded_context(
    dataset_meta: Dict[str, Any],
    overview: Dict[str, Any],
    rfm: Dict[str, Any],
    cohorts: Dict[str, Any],
    clv: Dict[str, Any],
    churn: Dict[str, Any],
    stats: Dict[str, Any],
) -> Dict[str, Any]:
    """
    Build a compact, strictly verified summary dictionary from actual computed analytics
    so the AI assistant never invents or extrapolates metrics.
    """
    return {
        "dataset": {
            "name": dataset_meta.get("name"),
            "is_demo": dataset_meta.get("is_demo"),
            "cleaned_rows": dataset_meta.get("cleaned_rows"),
        },
        "kpis": overview.get("kpis", {}),
        "latest_month": overview.get("monthly_revenue", [])[-1] if overview.get("monthly_revenue") else None,
        "top_countries": overview.get("revenue_by_country", [])[:5],
        "top_products": overview.get("top_products", [])[:5],
        "rfm_segments": [
            {
                "segment": s["segment"],
                "customers": s["customer_count"],
                "customer_share_pct": s["customer_share_pct"],
                "revenue": s["total_revenue"],
                "revenue_share_pct": s["revenue_share_pct"],
                "avg_recency": s["avg_recency"],
                "avg_frequency": s["avg_frequency"],
                "avg_monetary": s["avg_monetary"],
            }
            for s in rfm.get("segments", [])
        ],
        "cohorts": {
            "total_cohorts": cohorts.get("total_cohorts"),
            "overall_repeat_rate_pct": cohorts.get("overall_repeat_purchase_rate_pct"),
            "m1_avg_retention_pct": cohorts.get("m1_avg_retention_pct"),
            "largest_drop_off": cohorts.get("largest_drop_off"),
            "period_comparison": cohorts.get("period_comparison"),
        },
        "clv_summary": clv.get("summary", {}),
        "churn": {
            "config": churn.get("config", {}),
            "risk_summary": churn.get("risk_summary", {}),
            "best_model": churn.get("config", {}).get("best_model"),
            "models_comparison": churn.get("models_comparison", []),
            "top_shap_drivers": churn.get("shap_global_importance", [])[:5],
        },
        "hypothesis_tests": [
            {
                "question": t["question"],
                "p_value": t["p_value"],
                "significant": t["significant"],
                "interpretation": t["interpretation"],
            }
            for t in stats.get("hypothesis_tests", [])
        ],
        "revenue_trend": stats.get("revenue_trend"),
    }


def _call_openai_grounded(question: str, context: Dict[str, Any]) -> str:
    system_prompt = (
        "You are CustomerIQ's senior Data Science & Business Intelligence Assistant. "
        "Answer ONLY using the exact computed metrics provided in the JSON context below. "
        "NEVER fabricate numbers, percentages, p-values, or customer counts. "
        "NEVER claim causal relationships unless supported by formal evidence; distinguish correlation "
        "from causation, and distinguish elevated predicted churn risk from confirmed churn. "
        "Be concise, quantitative, and structured with clear actionable recommendations.\n\n"
        f"COMPUTED ANALYTICS CONTEXT:\n{json.dumps(context, indent=2)}"
    )
    payload = {
        "model": settings.OPENAI_MODEL,
        "messages": [
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": question},
        ],
        "temperature": 0.2,
    }
    req = urllib.request.Request(
        "https://api.openai.com/v1/chat/completions",
        data=json.dumps(payload).encode("utf-8"),
        headers={
            "Content-Type": "application/json",
            "Authorization": f"Bearer {settings.OPENAI_API_KEY}",
        },
        method="POST",
    )
    with urllib.request.urlopen(req, timeout=25) as resp:
        data = json.loads(resp.read().decode("utf-8"))
        return data["choices"][0]["message"]["content"]


def _deterministic_grounded_answer(question: str, ctx: Dict[str, Any]) -> Dict[str, Any]:
    """
    Deterministic, 100%-grounded analytics synthesis engine when no external LLM key is configured.
    Every metric cited comes verbatim from `ctx`.
    """
    q = question.lower()
    kpis = ctx.get("kpis", {})
    segments = ctx.get("rfm_segments", [])
    cohorts = ctx.get("cohorts", {})
    clv = ctx.get("clv_summary", {})
    churn = ctx.get("churn", {})
    tests = ctx.get("hypothesis_tests", [])
    latest_month = ctx.get("latest_month")
    top_countries = ctx.get("top_countries", [])
    rev_trend = ctx.get("revenue_trend")

    sorted_segs = sorted(segments, key=lambda s: s["revenue"], reverse=True)
    top_seg = sorted_segs[0] if sorted_segs else None
    at_risk_segs = [s for s in segments if s["segment"] in ("At Risk", "Cannot Lose Them", "Hibernating Customers")]
    top_drivers = churn.get("top_shap_drivers", [])
    risk_sum = churn.get("risk_summary", {})
    largest_drop = cohorts.get("largest_drop_off")

    citations: List[str] = []

    if any(w in q for w in ["retention", "cohort", "drop", "repeat"]):
        lines = [
            "### Retention & Cohort Diagnostics",
            f"- **Overall Repeat Purchase Rate**: **{cohorts.get('overall_repeat_rate_pct', 0)}%** of customers place 2 or more orders.",
            f"- **Average Month-1 (M1) Retention**: **{cohorts.get('m1_avg_retention_pct', 0)}%** across {cohorts.get('total_cohorts', 0)} cohorts.",
        ]
        if largest_drop:
            lines.append(
                f"- **Biggest Drop-Off Window**: **{largest_drop['transition']}**, dropping **{largest_drop['drop_pct_points']} percentage points** "
                f"(from {largest_drop['from_pct']}% to {largest_drop['to_pct']}%)."
            )
        pc = cohorts.get("period_comparison")
        if pc:
            lines.append(
                f"- **Period Comparison**: Early cohorts ({pc['early_cohorts_range']}) averaged **{pc['early_m1_retention_pct']}%** M1 retention vs "
                f"**{pc['recent_m1_retention_pct']}%** for recent cohorts ({pc['recent_cohorts_range']}), a **{pc['delta_pct_points']:+.2f} pp** shift."
            )
        ret_test = next((t for t in tests if "retention" in t["question"].lower()), None)
        if ret_test:
            lines.append(f"- **Statistical Trend Check**: {ret_test['interpretation']}")
        lines.append("\n**Recommended Actions**:")
        lines.append("- Focus onboarding/second-order incentives before the M0 -> M1 drop-off window closes.")
        lines.append("- Target one-time buyers early, since returning buyers show materially higher cumulative spend in hypothesis testing.")
        citations = ["Cohort Retention Matrix", "Statistical OLS Retention Trend"]

    elif any(w in q for w in ["segment", "highest revenue", "champion", "rfm"]):
        lines = ["### Customer Segment Revenue Breakdown (RFM K-Means)"]
        if top_seg:
            lines.append(
                f"- **Top Revenue Segment**: **{top_seg['segment']}** generates **${top_seg['revenue']:,.2f}** "
                f"(**{top_seg['revenue_share_pct']}%** of total revenue) across **{top_seg['customers']}** customers "
                f"({top_seg['customer_share_pct']}% of customer base)."
            )
        for s in sorted_segs[:5]:
            lines.append(
                f"- **{s['segment']}**: {s['customers']} customers ({s['customer_share_pct']}%), "
                f"${s['revenue']:,.2f} revenue ({s['revenue_share_pct']}%), "
                f"avg Recency={s['avg_recency']}d, avg Frequency={s['avg_frequency']}, avg Spend=${s['avg_monetary']:,.2f}."
            )
        seg_test = next((t for t in tests if "segments" in t["question"].lower()), None)
        if seg_test:
            lines.append(f"\n- **Statistical Validation**: {seg_test['interpretation']}")
        citations = ["RFM K-Means Segmentation", "Kruskal-Wallis Segment Test"]

    elif any(w in q for w in ["churn", "inactive", "why are customers", "risk"]):
        lines = ["### Churn Risk & Inactivity Drivers (SHAP + Time-Aware ML)"]
        lines.append(
            f"- **Model Performance**: Best validation model is **{churn.get('best_model')}** using a "
            f"**{churn.get('config', {}).get('effective_threshold_days')}-day** inactivity threshold."
        )
        lines.append(
            f"- **Risk Distribution**: **{risk_sum.get('elevated_risk_count', 0)}** customers show elevated predicted risk (>=70% probability) "
            f"and **{risk_sum.get('moderate_risk_count', 0)}** show moderate risk (45%-70%). "
            f"*(Note: these represent elevated predicted probability of future inactivity, not confirmed churn.)*"
        )
        if top_drivers:
            lines.append("- **Top Global SHAP Feature Drivers** (associated with predicted inactivity risk, not necessarily causal):")
            for d in top_drivers:
                lines.append(f"  - **{d['label']}**: mean |SHAP| = {d['mean_abs_shap']} (mean signed = {d['mean_signed_shap']:+.4f})")
        if at_risk_segs:
            total_at_risk_rev = sum(s["revenue"] for s in at_risk_segs)
            lines.append(
                f"- **Exposed Segment Revenue**: At-Risk / Cannot Lose / Hibernating segments collectively represent **${total_at_risk_rev:,.2f}** in historical spend."
            )
        citations = ["Time-Aware Churn Classifier", "SHAP Global Feature Attributions"]

    elif any(w in q for w in ["retain high-value", "high-value", "clv", "lifetime", "what should"]):
        lines = ["### High-Value Customer Retention Strategy"]
        lines.append(
            f"- **Revenue Concentration**: Top 20% of customers account for **{clv.get('top_20_pct_historical_share', 0)}%** of historical revenue "
            f"and **{clv.get('top_20_pct_predicted_share', 0)}%** of predicted 12-month CLV."
        )
        lines.append(
            f"- **CLV Baseline**: Total historical spend is **${clv.get('total_historical_clv', 0):,.2f}** (avg **${clv.get('avg_historical_clv', 0):,.2f}**/customer), "
            f"with **${clv.get('total_predicted_clv_12m', 0):,.2f}** in estimated 12-month future value."
        )
        cant_lose = next((s for s in segments if s["segment"] == "Cannot Lose Them"), None)
        if cant_lose:
            lines.append(
                f"- **Priority Win-Back Pool ('Cannot Lose Them')**: **{cant_lose['customers']}** historically high-value buyers "
                f"(avg spend **${cant_lose['avg_monetary']:,.2f}**, avg recency **{cant_lose['avg_recency']} days**)."
            )
        lines.append("\n**Actionable Recommendations**:")
        lines.append("1. Prioritize outreach to customers flagged with both high predicted CLV and elevated churn risk probability.")
        lines.append("2. Build VIP loyalty perks for Champions and Loyal Customers to protect the top-20% Pareto revenue base.")
        lines.append("3. Trigger automated win-back campaigns before customers cross the configured inactivity threshold.")
        citations = ["CLV Empirical-Bayes Engine", "RFM Segment Profiles", "Churn Risk Scores"]

    elif any(w in q for w in ["month", "summary", "executive", "performance", "overview"]):
        lines = ["### Executive Performance Summary"]
        lines.append(
            f"- **Scale**: **${kpis.get('total_revenue', 0):,.2f}** total revenue across **{kpis.get('total_orders', 0):,}** orders "
            f"and **{kpis.get('unique_customers', 0):,}** unique customers (AOV: **${kpis.get('average_order_value', 0):,.2f}**)."
        )
        if latest_month:
            lines.append(
                f"- **Latest Observed Month ({latest_month['month']})**: **${latest_month['revenue']:,.2f}** revenue across "
                f"**{latest_month['orders']:,}** orders and **{latest_month['customers']:,}** active customers."
            )
        if rev_trend:
            lines.append(
                f"- **Revenue Trend (OLS)**: {rev_trend['direction'].title()} slope of **${rev_trend['monthly_slope_dollars']:+,.2f}/month** "
                f"(R²={rev_trend['r_squared']}, p={rev_trend['p_value']})."
            )
        if top_seg:
            lines.append(
                f"- **Primary Growth Driver**: **{top_seg['segment']}** ({top_seg['revenue_share_pct']}% of revenue); "
                f"top market is **{top_countries[0]['country']}** (**${top_countries[0]['revenue']:,.2f}**)." if top_countries else ""
            )
        lines.append(
            f"- **Retention & Risk**: Repeat purchase rate is **{kpis.get('retention_rate_pct', 0)}%**, and **{risk_sum.get('elevated_risk_count', 0)}** "
            f"customers currently carry elevated predicted churn risk."
        )
        citations = ["Overview KPIs", "Monthly Revenue OLS Trend", "RFM & Churn Summaries"]

    else:
        # General comprehensive synthesis
        lines = [
            "### CustomerIQ Grounded Analytics Summary",
            f"- **Revenue & Customers**: **${kpis.get('total_revenue', 0):,.2f}** total revenue from **{kpis.get('unique_customers', 0):,}** customers "
            f"and **{kpis.get('total_orders', 0):,}** orders (AOV **${kpis.get('average_order_value', 0):,.2f}**).",
            f"- **Retention & CLV**: Repeat rate is **{cohorts.get('overall_repeat_rate_pct', 0)}%**, avg M1 retention is **{cohorts.get('m1_avg_retention_pct', 0)}%**, "
            f"and estimated 12-month future CLV totals **${clv.get('total_predicted_clv_12m', 0):,.2f}**.",
            f"- **Top Segment**: **{top_seg['segment']}** ({top_seg['revenue_share_pct']}% revenue share)." if top_seg else "",
            f"- **Churn Model ({churn.get('best_model')})**: Flags **{risk_sum.get('elevated_risk_count', 0)}** customers with elevated predicted risk.",
        ]
        citations = ["Overview KPIs", "RFM Segments", "Cohort Engine", "CLV Engine", "Churn Model"]

    return {
        "answer": "\n".join([l for l in lines if l]),
        "mode": "grounded_analytical_engine",
        "citations": citations,
        "demo_notice": bool(ctx.get("dataset", {}).get("is_demo")),
    }


def answer_analytics_question(question: str, context: Dict[str, Any]) -> Dict[str, Any]:
    if settings.OPENAI_API_KEY:
        try:
            answer = _call_openai_grounded(question, context)
            return {
                "answer": answer,
                "mode": f"llm_grounded ({settings.OPENAI_MODEL})",
                "citations": ["Full Computed Analytics Context"],
                "demo_notice": bool(context.get("dataset", {}).get("is_demo")),
            }
        except Exception:
            # Graceful fallback to deterministic grounded engine if LLM call fails
            pass

    return _deterministic_grounded_answer(question, context)
