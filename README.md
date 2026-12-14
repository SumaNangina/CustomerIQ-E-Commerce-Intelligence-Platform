# CustomerIQ — AI-Powered E-Commerce Customer Intelligence Platform

CustomerIQ is an end-to-end Data Science, Machine Learning, and Executive Analytics platform built for analyzing real e-commerce transaction data (modeled on the **UCI Online Retail** dataset). It separates a reproducible Python Data Science pipeline from a modular FastAPI backend and a dark-themed React + TypeScript executive UI.

---

## Architecture

```
d:\CustomerIQ
├── backend/
│   ├── app/
│   │   ├── main.py                     # FastAPI entrypoint & CORS/lifespan setup
│   │   ├── config.py                   # Environment settings
│   │   ├── database.py                 # PostgreSQL engine (with optional SQLite dev fallback)
│   │   ├── models.py                   # SQLAlchemy ORM tables (dataset_metadata, transactions)
│   │   ├── services/
│   │   │   └── analytics_store.py      # Persistence & cached analytical orchestration
│   │   ├── ds_pipeline/                # Standalone Data Science & ML modules
│   │   │   ├── ingestion.py            # CSV/XLSX parsing, UCI schema validation, labeled demo dataset
│   │   │   ├── cleaning.py             # Missing CustomerID, duplicates, cancellations, IQR outliers
│   │   │   ├── rfm_engine.py           # Log1p + StandardScaler + K-Means + Elbow/Silhouette + quantile naming
│   │   │   ├── cohort_engine.py        # Acquisition cohorts, retention matrix, repeat purchase & drop-offs
│   │   │   ├── clv_engine.py           # Historical CLV vs Empirical-Bayes retention-adjusted 12m CLV
│   │   │   ├── churn_engine.py         # Time-aware split, LR/RF/XGBoost, ROC/PR, SHAP attributions
│   │   │   ├── stats_engine.py         # Shapiro/Levene checks, Mann-Whitney U, Kruskal-Wallis, OLS, 95% CIs
│   │   │   └── ai_engine.py            # Strictly grounded BI Q&A (OpenAI optional + deterministic engine)
│   │   └── routers/                    # Separate REST API modules per analytical pillar
│   └── tests/                          # Pytest suite for cleaning, RFM, cohorts, CLV, churn, and stats
└── frontend/                           # React + TypeScript + Tailwind + Recharts + Framer Motion
```

---

## Data Science & ML Methodology

1. **Ingestion & Cleaning (`ingestion.py`, `cleaning.py`)**:
   - Validates UCI Online Retail schema (`InvoiceNo`, `StockCode`, `Description`, `Quantity`, `InvoiceDate`, `UnitPrice`, `CustomerID`, `Country`).
   - Audits and drops missing `CustomerID`s, duplicate rows, invalid dates, non-positive `UnitPrice`s, and cancellation records (`InvoiceNo` starting with `C` or `Quantity <= 0`), reporting exact excluded row counts and cancellation gross value.
   - Clearly separates **Demo Dataset** mode from uploaded real datasets.
2. **RFM Segmentation (`rfm_engine.py`)**:
   - Computes Recency, Frequency, and Monetary metrics, applies `log1p` + `StandardScaler`, evaluates `K = 2..8` using Inertia (Elbow Method) and Silhouette Score, and assigns canonical segment labels (`Champions`, `Loyal Customers`, `Potential Loyalists`, `New Customers`, `At Risk`, `Cannot Lose Them`, `Hibernating Customers`) strictly from cluster centroid quantiles.
3. **Cohort & Retention (`cohort_engine.py`)**:
   - Assigns each customer to their first purchase month (`M0`) and computes active customer retention across `M0..Mn`, overall repeat purchase rate, early vs recent cohort M+1 comparisons, and peak drop-off windows.
4. **Customer Lifetime Value (`clv_engine.py`)**:
   - Distinguishes **Historical CLV** (realized spend) from **Predicted CLV (12-Month)** using Empirical-Bayes smoothed monthly order rates, interpurchase-interval `P(Alive)` survival probabilities, and Gamma-Gamma-style shrunk AOV. Includes Pareto concentration curves.
5. **Time-Aware Churn Risk Prediction (`churn_engine.py`)**:
   - Prevents data leakage by separating an **Observation Window** (`<= cutoff_date`) from a **Target Window** (`cutoff_date + threshold_days`), engineering features solely prior to `cutoff_date`.
   - Trains **Logistic Regression**, **Random Forest**, and **XGBoost** with class-imbalance weighting (`class_weight='balanced'` / `scale_pos_weight`).
   - Evaluates Precision, Recall, F1, ROC-AUC, PR-AUC, Confusion Matrix, and computes **SHAP** global and per-customer feature attributions. Predictions are framed strictly as *Elevated Predicted Churn Risk*, never confirmed churn.
6. **Statistical Analysis (`stats_engine.py`)**:
   - Checks normality (Shapiro-Wilk) and variance homogeneity (Levene's test) before running Mann-Whitney U, Kruskal-Wallis H, Spearman correlations, OLS trend regressions, and 95% confidence intervals across 5 core business questions.

---

## Local Setup

### 1. Backend (Python 3.11+ / FastAPI)

```bash
cd backend
python -m venv .venv
# Windows:
.venv\Scripts\activate
# macOS/Linux:
# source .venv/bin/activate

pip install -r requirements.txt
cp .env.example .env
```

Configure PostgreSQL in `.env` (or keep `USE_SQLITE_FALLBACK=true` for zero-config local execution):

```bash
uvicorn app.main:app --reload --port 8000
```

### 2. Frontend (React + TypeScript + Vite)

```bash
cd frontend
npm install
npm run dev
```

Open `http://localhost:5173`. Vite proxies `/api/*` requests directly to `http://127.0.0.1:8000`.

### 3. Running Unit Tests

```bash
cd backend
.venv\Scripts\python -m pytest -v
```

---

## Sample API Requests

```bash
# Health check
curl http://127.0.0.1:8000/api/health

# Executive Overview with filters
curl "http://127.0.0.1:8000/api/overview?country=United%20Kingdom"

# RFM Clustering with K=5
curl "http://127.0.0.1:8000/api/rfm?n_clusters=5"

# Time-aware Churn Prediction (90-day inactivity threshold)
curl "http://127.0.0.1:8000/api/churn?inactivity_threshold=90"

# Statistical Hypothesis Tests
curl http://127.0.0.1:8000/api/stats

# Grounded AI BI Assistant Query
curl -X POST http://127.0.0.1:8000/api/ai/ask \
  -H "Content-Type: application/json" \
  -d '{"question": "Which customer segment generates the highest revenue?"}'

# Download Executive PDF Report
curl -o CustomerIQ_Executive_Report.pdf http://127.0.0.1:8000/api/reports/executive-pdf
```
