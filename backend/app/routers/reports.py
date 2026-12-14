import io
from datetime import datetime, timezone
from fastapi import APIRouter, Depends
from fastapi.responses import StreamingResponse
from fpdf import FPDF
from sqlalchemy.orm import Session
from ..database import get_db
from ..services.analytics_store import store
from .overview import compute_overview_data

router = APIRouter(prefix="/api/reports", tags=["Reports & Exports"])


def _safe_ascii(text: str) -> str:
    return (
        str(text)
        .replace("\u2014", "-")
        .replace("\u2013", "-")
        .replace("\u2265", ">=")
        .replace("\u2264", "<=")
        .replace("\u00d7", "x")
        .replace("\u03c1", "rho")
        .replace("\u03b1", "alpha")
        .encode("latin-1", "replace")
        .decode("latin-1")
    )


@router.get("/executive-pdf")
def generate_executive_pdf(db: Session = Depends(get_db)):
    store.ensure_loaded(db)
    overview = compute_overview_data()
    rfm = store.get_rfm()
    cohorts = store.get_cohorts()
    clv = store.get_clv()
    churn = store.get_churn()
    stats = store.get_stats()

    kpis = overview["kpis"]
    meta = store.active_meta
    is_demo = bool(meta.get("is_demo"))

    pdf = FPDF()
    pdf.set_auto_page_break(auto=True, margin=15)
    pdf.add_page()

    # Header
    pdf.set_font("Helvetica", "B", 18)
    pdf.cell(0, 10, _safe_ascii("CustomerIQ - Executive Customer Intelligence Report"), new_x="LMARGIN", new_y="NEXT")
    pdf.set_font("Helvetica", "", 10)
    pdf.set_text_color(90, 90, 90)
    pdf.cell(
        0,
        6,
        _safe_ascii(
            f"Dataset: {meta.get('name')} | Type: {'DEMO DATASET (Synthetic)' if is_demo else 'Uploaded/Real Dataset'} | "
            f"Generated: {datetime.now(timezone.utc).strftime('%Y-%m-%d %H:%M UTC')}"
        ),
        new_x="LMARGIN",
        new_y="NEXT",
    )
    pdf.ln(4)

    # Section 1: KPIs
    pdf.set_text_color(15, 23, 42)
    pdf.set_font("Helvetica", "B", 13)
    pdf.cell(0, 8, "1. Executive Performance KPIs", new_x="LMARGIN", new_y="NEXT")
    pdf.set_font("Helvetica", "", 10)
    kpi_lines = [
        f"Total Revenue: ${kpis['total_revenue']:,.2f}   |   Total Orders: {kpis['total_orders']:,}   |   Unique Customers: {kpis['unique_customers']:,}",
        f"Average Order Value: ${kpis['average_order_value']:,.2f}   |   Repeat Retention Rate: {kpis['retention_rate_pct']}%   |   Est. Total CLV/Cust: ${kpis['estimated_clv']:,.2f}",
        f"Top 20% Pareto Historical Share: {clv['summary']['top_20_pct_historical_share']}%   |   12-Month Predicted Total CLV: ${clv['summary']['total_predicted_clv_12m']:,.2f}",
    ]
    for line in kpi_lines:
        pdf.cell(0, 6, _safe_ascii(line), new_x="LMARGIN", new_y="NEXT")
    pdf.ln(4)

    # Section 2: RFM Segmentation
    pdf.set_font("Helvetica", "B", 13)
    pdf.cell(0, 8, _safe_ascii(f"2. RFM Customer Segmentation (K={rfm['chosen_k']}, Silhouette={rfm['silhouette_score']})"), new_x="LMARGIN", new_y="NEXT")
    pdf.set_font("Helvetica", "B", 9)
    pdf.cell(50, 6, "Segment", border=1)
    pdf.cell(25, 6, "Customers", border=1)
    pdf.cell(35, 6, "Revenue", border=1)
    pdf.cell(25, 6, "Rev Share", border=1)
    pdf.cell(25, 6, "Avg Rec", border=1)
    pdf.cell(25, 6, "Avg Freq", border=1, new_x="LMARGIN", new_y="NEXT")

    pdf.set_font("Helvetica", "", 9)
    for seg in rfm["segments"]:
        pdf.cell(50, 6, _safe_ascii(seg["segment"]), border=1)
        pdf.cell(25, 6, f"{seg['customer_count']:,}", border=1)
        pdf.cell(35, 6, f"${seg['total_revenue']:,.0f}", border=1)
        pdf.cell(25, 6, f"{seg['revenue_share_pct']}%", border=1)
        pdf.cell(25, 6, f"{seg['avg_recency']}d", border=1)
        pdf.cell(25, 6, f"{seg['avg_frequency']}", border=1, new_x="LMARGIN", new_y="NEXT")
    pdf.ln(4)

    # Section 3: Cohort Retention
    pdf.set_x(pdf.l_margin)
    pdf.set_font("Helvetica", "B", 13)
    pdf.cell(0, 8, "3. Cohort & Retention Analysis", new_x="LMARGIN", new_y="NEXT")
    pdf.set_font("Helvetica", "", 10)
    pdf.multi_cell(
        pdf.epw,
        5.5,
        _safe_ascii(
            f"Cohorts Analyzed: {cohorts['total_cohorts']} | Overall Repeat Purchase Rate: {cohorts['overall_repeat_purchase_rate_pct']}% | "
            f"Avg Month-1 (M1) Retention: {cohorts['m1_avg_retention_pct']}%."
        ),
        new_x="LMARGIN",
        new_y="NEXT",
    )
    if cohorts.get("largest_drop_off"):
        ld = cohorts["largest_drop_off"]
        pdf.multi_cell(
            pdf.epw,
            5.5,
            _safe_ascii(f"Largest Drop-Off Window: {ld['transition']} (-{ld['drop_pct_points']} pp, from {ld['from_pct']}% to {ld['to_pct']}%)."),
            new_x="LMARGIN",
            new_y="NEXT",
        )
    pdf.ln(4)

    # Section 4: Churn Model Evaluation
    pdf.set_x(pdf.l_margin)
    pdf.set_font("Helvetica", "B", 13)
    pdf.cell(0, 8, _safe_ascii(f"4. Time-Aware Churn Risk Model Evaluation ({churn['config']['effective_threshold_days']}d Threshold)"), new_x="LMARGIN", new_y="NEXT")
    pdf.set_font("Helvetica", "B", 9)
    pdf.cell(45, 6, "Model", border=1)
    pdf.cell(25, 6, "Precision", border=1)
    pdf.cell(25, 6, "Recall", border=1)
    pdf.cell(25, 6, "F1-Score", border=1)
    pdf.cell(25, 6, "ROC-AUC", border=1)
    pdf.cell(25, 6, "PR-AUC", border=1, new_x="LMARGIN", new_y="NEXT")

    pdf.set_font("Helvetica", "", 9)
    for m in churn["models_comparison"]:
        pdf.cell(45, 6, _safe_ascii(m["model"]), border=1)
        pdf.cell(25, 6, f"{m['precision']:.3f}", border=1)
        pdf.cell(25, 6, f"{m['recall']:.3f}", border=1)
        pdf.cell(25, 6, f"{m['f1_score']:.3f}", border=1)
        pdf.cell(25, 6, f"{m['roc_auc']:.3f}", border=1)
        pdf.cell(25, 6, f"{m['pr_auc']:.3f}", border=1, new_x="LMARGIN", new_y="NEXT")
    pdf.ln(2)
    pdf.set_font("Helvetica", "", 9)
    pdf.multi_cell(
        pdf.epw,
        5,
        _safe_ascii(
            f"Best Model: {churn['config']['best_model']} | Elevated Predicted Risk Customers (>=70%): "
            f"{churn['risk_summary']['elevated_risk_count']} | Moderate Risk: {churn['risk_summary']['moderate_risk_count']}."
        ),
        new_x="LMARGIN",
        new_y="NEXT",
    )
    pdf.ln(4)

    # Section 5: Statistical Hypothesis Tests
    pdf.set_x(pdf.l_margin)
    pdf.set_font("Helvetica", "B", 13)
    pdf.cell(0, 8, "5. Statistical Hypothesis Testing Findings", new_x="LMARGIN", new_y="NEXT")
    pdf.set_font("Helvetica", "", 9)
    for ht in stats["hypothesis_tests"]:
        pdf.set_x(pdf.l_margin)
        pdf.set_font("Helvetica", "B", 9.5)
        pdf.multi_cell(
            pdf.epw,
            5,
            _safe_ascii(f"- {ht['question']} (p={ht['p_value']:.4g}, Significant={'Yes' if ht['significant'] else 'No'})"),
            new_x="LMARGIN",
            new_y="NEXT",
        )
        pdf.set_x(pdf.l_margin)
        pdf.set_font("Helvetica", "", 9)
        pdf.multi_cell(
            pdf.epw,
            4.8,
            _safe_ascii(f"  {ht['interpretation']}"),
            new_x="LMARGIN",
            new_y="NEXT",
        )
        pdf.ln(1.5)

    pdf_bytes = bytes(pdf.output())
    return StreamingResponse(
        io.BytesIO(pdf_bytes),
        media_type="application/pdf",
        headers={"Content-Disposition": "attachment; filename=CustomerIQ_Executive_Report.pdf"},
    )
