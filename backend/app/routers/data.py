import io
import zipfile
import urllib.request
from fastapi import APIRouter, Depends, UploadFile, File, HTTPException, Query
from sqlalchemy.orm import Session
from ..database import get_db
from ..services.analytics_store import store
from ..ds_pipeline.ingestion import parse_uploaded_file, generate_demo_dataset

router = APIRouter(prefix="/api/data", tags=["Data Pipeline"])


@router.get("/status")
def get_data_status(db: Session = Depends(get_db)):
    store.ensure_loaded(db)
    df = store.cleaned_df
    countries = sorted(df["Country"].dropna().unique().tolist()) if not df.empty else []
    top_prods = (
        df.groupby("Description")["TotalPrice"]
        .sum()
        .sort_values(ascending=False)
        .head(40)
        .index.tolist()
        if not df.empty
        else []
    )
    return {
        "metadata": store.active_meta,
        "filter_options": {
            "countries": countries,
            "products": top_prods,
            "min_date": df["InvoiceDate"].min().strftime("%Y-%m-%d") if not df.empty else None,
            "max_date": df["InvoiceDate"].max().strftime("%Y-%m-%d") if not df.empty else None,
        },
    }


@router.get("/preview")
def get_data_preview(
    limit: int = Query(default=50, ge=1, le=200),
    offset: int = Query(default=0, ge=0),
    db: Session = Depends(get_db),
):
    store.ensure_loaded(db)
    df = store.cleaned_df
    total = int(len(df))
    slice_df = df.iloc[offset : offset + limit].copy()
    records = [
        {
            "InvoiceNo": str(r["InvoiceNo"]),
            "StockCode": str(r["StockCode"]),
            "Description": str(r["Description"]),
            "Quantity": int(r["Quantity"]),
            "InvoiceDate": r["InvoiceDate"].strftime("%Y-%m-%d %H:%M"),
            "UnitPrice": round(float(r["UnitPrice"]), 2),
            "CustomerID": str(r["CustomerID"]),
            "Country": str(r["Country"]),
            "TotalPrice": round(float(r["TotalPrice"]), 2),
        }
        for _, r in slice_df.iterrows()
    ]
    return {
        "total_rows": total,
        "offset": offset,
        "limit": limit,
        "rows": records,
    }


@router.post("/upload")
async def upload_dataset(
    file: UploadFile = File(...),
    db: Session = Depends(get_db),
):
    if not file.filename:
        raise HTTPException(status_code=400, detail="No filename provided.")
    content = await file.read()
    if not content:
        raise HTTPException(status_code=400, detail="Uploaded file is empty.")
    try:
        raw_df = parse_uploaded_file(content, file.filename)
        meta = store.persist_and_activate(
            db=db,
            raw_df=raw_df,
            name=file.filename,
            is_demo=False,
            source_type="upload",
        )
        return {"status": "ok", "metadata": meta}
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc))
    except Exception as exc:
        raise HTTPException(status_code=500, detail=f"Failed to process uploaded dataset: {exc}")


@router.post("/load-demo")
def load_demo_dataset(db: Session = Depends(get_db)):
    try:
        raw_df = generate_demo_dataset(seed=42, n_customers=650)
        meta = store.persist_and_activate(
            db=db,
            raw_df=raw_df,
            name="UCI Online Retail Schema — Demo Dataset (Clearly Labeled)",
            is_demo=True,
            source_type="demo",
        )
        return {"status": "ok", "metadata": meta}
    except Exception as exc:
        raise HTTPException(status_code=500, detail=f"Failed to generate demo dataset: {exc}")


@router.post("/fetch-uci")
def fetch_official_uci_dataset(db: Session = Depends(get_db)):
    """
    Attempt to download and ingest the official UCI Online Retail dataset (ID 352).
    """
    uci_zip_url = "https://archive.ics.uci.edu/static/public/352/online+retail.zip"
    try:
        req = urllib.request.Request(uci_zip_url, headers={"User-Agent": "CustomerIQ/1.0"})
        with urllib.request.urlopen(req, timeout=30) as resp:
            zip_bytes = resp.read()
        with zipfile.ZipFile(io.BytesIO(zip_bytes)) as zf:
            excel_names = [n for n in zf.namelist() if n.lower().endswith((".xlsx", ".xls", ".csv"))]
            if not excel_names:
                raise ValueError("UCI archive did not contain an Excel or CSV file.")
            target = excel_names[0]
            file_bytes = zf.read(target)
            raw_df = parse_uploaded_file(file_bytes, target)
            meta = store.persist_and_activate(
                db=db,
                raw_df=raw_df,
                name="UCI Online Retail (Official Dataset #352)",
                is_demo=False,
                source_type="uci",
            )
            return {"status": "ok", "metadata": meta}
    except Exception as exc:
        raise HTTPException(
            status_code=502,
            detail=(
                f"Could not download official UCI Online Retail dataset directly ({exc}). "
                "You can download 'Online Retail.xlsx' from https://archive.ics.uci.edu/dataset/352/online+retail "
                "and upload it directly using CSV/XLSX upload."
            ),
        )
