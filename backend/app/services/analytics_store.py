import json
import pandas as pd
from typing import Dict, Any, Optional, Tuple
from sqlalchemy.orm import Session
from ..models import DatasetMetadata, TransactionRecord
from ..ds_pipeline.ingestion import generate_demo_dataset
from ..ds_pipeline.cleaning import clean_transactions
from ..ds_pipeline.rfm_engine import compute_rfm_analysis
from ..ds_pipeline.cohort_engine import compute_cohort_analysis
from ..ds_pipeline.clv_engine import compute_clv_analysis
from ..ds_pipeline.churn_engine import run_churn_prediction
from ..ds_pipeline.stats_engine import compute_statistical_analysis


class AnalyticsStore:
    """
    Central stateful analytical coordinator separating Data Science computation
    from FastAPI routing and handling PostgreSQL/SQLite persistence.
    """

    def __init__(self) -> None:
        self.active_dataset_id: Optional[int] = None
        self.active_meta: Dict[str, Any] = {}
        self.cleaned_df: pd.DataFrame = pd.DataFrame()
        self.cache: Dict[str, Any] = {}

    def _clear_cache(self) -> None:
        self.cache = {}

    def persist_and_activate(
        self,
        db: Session,
        raw_df: pd.DataFrame,
        name: str,
        is_demo: bool,
        source_type: str,
    ) -> Dict[str, Any]:
        cleaned_df, summary = clean_transactions(raw_df)
        if cleaned_df.empty:
            raise ValueError("Dataset produced zero valid rows after cleaning.")

        meta = DatasetMetadata(
            name=name,
            is_demo=is_demo,
            source_type=source_type,
            raw_rows=summary["raw_rows"],
            cleaned_rows=summary["cleaned_rows"],
            cleaning_summary_json=json.dumps(summary),
        )
        db.add(meta)
        db.commit()
        db.refresh(meta)

        # Persist cleaned transactions in bulk batches
        records = [
            {
                "dataset_id": meta.id,
                "invoice_no": str(r["InvoiceNo"]),
                "stock_code": str(r["StockCode"]),
                "description": str(r["Description"])[:512],
                "quantity": int(r["Quantity"]),
                "invoice_date": r["InvoiceDate"].to_pydatetime(),
                "unit_price": float(r["UnitPrice"]),
                "customer_id": str(r["CustomerID"]),
                "country": str(r["Country"])[:128],
                "total_price": float(r["TotalPrice"]),
            }
            for _, r in cleaned_df.iterrows()
        ]

        batch_size = 5000
        for i in range(0, len(records), batch_size):
            db.bulk_insert_mappings(TransactionRecord, records[i : i + batch_size])
        db.commit()

        self.active_dataset_id = meta.id
        self.active_meta = {
            "id": meta.id,
            "name": meta.name,
            "is_demo": bool(meta.is_demo),
            "source_type": meta.source_type,
            "raw_rows": meta.raw_rows,
            "cleaned_rows": meta.cleaned_rows,
            "uploaded_at": meta.uploaded_at.isoformat() if meta.uploaded_at else None,
            "cleaning_summary": summary,
        }
        self.cleaned_df = cleaned_df.reset_index(drop=True)
        self._clear_cache()
        return self.active_meta

    def ensure_loaded(self, db: Session) -> None:
        if not self.cleaned_df.empty and self.active_dataset_id is not None:
            return

        latest = db.query(DatasetMetadata).order_by(DatasetMetadata.id.desc()).first()
        if latest is not None:
            rows = (
                db.query(TransactionRecord)
                .filter(TransactionRecord.dataset_id == latest.id)
                .all()
            )
            if rows:
                df = pd.DataFrame([
                    {
                        "InvoiceNo": r.invoice_no,
                        "StockCode": r.stock_code,
                        "Description": r.description,
                        "Quantity": r.quantity,
                        "InvoiceDate": r.invoice_date,
                        "UnitPrice": r.unit_price,
                        "CustomerID": r.customer_id,
                        "Country": r.country,
                        "TotalPrice": r.total_price,
                    }
                    for r in rows
                ])
                df["InvoiceDate"] = pd.to_datetime(df["InvoiceDate"])
                self.active_dataset_id = latest.id
                self.active_meta = {
                    "id": latest.id,
                    "name": latest.name,
                    "is_demo": bool(latest.is_demo),
                    "source_type": latest.source_type,
                    "raw_rows": latest.raw_rows,
                    "cleaned_rows": latest.cleaned_rows,
                    "uploaded_at": latest.uploaded_at.isoformat() if latest.uploaded_at else None,
                    "cleaning_summary": json.loads(latest.cleaning_summary_json) if latest.cleaning_summary_json else {},
                }
                self.cleaned_df = df
                self._clear_cache()
                return

        # Bootstrap with clearly labeled demo dataset
        demo_raw = generate_demo_dataset(seed=42, n_customers=650)
        self.persist_and_activate(
            db=db,
            raw_df=demo_raw,
            name="UCI Online Retail Schema — Demo Dataset (Clearly Labeled)",
            is_demo=True,
            source_type="demo",
        )

    def get_filtered_df(
        self,
        start_date: Optional[str] = None,
        end_date: Optional[str] = None,
        country: Optional[str] = None,
        product: Optional[str] = None,
    ) -> pd.DataFrame:
        df = self.cleaned_df
        if df.empty:
            return df

        mask = pd.Series(True, index=df.index)
        if start_date:
            mask &= df["InvoiceDate"] >= pd.to_datetime(start_date)
        if end_date:
            mask &= df["InvoiceDate"] <= pd.to_datetime(end_date) + pd.Timedelta(days=1) - pd.Timedelta(seconds=1)
        if country and country.lower() != "all":
            mask &= df["Country"] == country
        if product and product.lower() != "all":
            mask &= (df["Description"] == product) | (df["StockCode"] == product)
        return df.loc[mask].copy()

    def get_rfm(self, n_clusters: Optional[int] = None) -> Dict[str, Any]:
        key = f"rfm_{n_clusters}"
        if key not in self.cache:
            self.cache[key] = compute_rfm_analysis(self.cleaned_df, n_clusters=n_clusters)
        return self.cache[key]

    def get_cohorts(self) -> Dict[str, Any]:
        if "cohorts" not in self.cache:
            self.cache["cohorts"] = compute_cohort_analysis(self.cleaned_df)
        return self.cache["cohorts"]

    def get_clv(self, horizon_months: int = 12) -> Dict[str, Any]:
        key = f"clv_{horizon_months}"
        if key not in self.cache:
            rfm_res = self.get_rfm()
            self.cache[key] = compute_clv_analysis(
                self.cleaned_df,
                rfm_customers_df=rfm_res["customers_df"],
                horizon_months=horizon_months,
            )
        return self.cache[key]

    def get_churn(self, inactivity_threshold_days: int = 90) -> Dict[str, Any]:
        key = f"churn_{inactivity_threshold_days}"
        if key not in self.cache:
            self.cache[key] = run_churn_prediction(
                self.cleaned_df,
                inactivity_threshold_days=inactivity_threshold_days,
            )
        return self.cache[key]

    def get_stats(self) -> Dict[str, Any]:
        if "stats" not in self.cache:
            rfm_res = self.get_rfm()
            cohorts_res = self.get_cohorts()
            self.cache["stats"] = compute_statistical_analysis(
                self.cleaned_df,
                rfm_customers_df=rfm_res["customers_df"],
                cohort_result=cohorts_res,
            )
        return self.cache["stats"]


store = AnalyticsStore()
