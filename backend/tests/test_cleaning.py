import pandas as pd
from datetime import datetime
from app.ds_pipeline.cleaning import clean_transactions
from app.ds_pipeline.ingestion import normalize_columns, validate_schema


def test_clean_transactions_removes_invalid_and_cancellations():
    raw = pd.DataFrame([
        # Valid row
        {"InvoiceNo": "536365", "StockCode": "85123A", "Description": "HEART HOLDER", "Quantity": 6, "InvoiceDate": "2025-01-10 10:00", "UnitPrice": 2.5, "CustomerID": "12345", "Country": "United Kingdom"},
        # Exact duplicate of valid row
        {"InvoiceNo": "536365", "StockCode": "85123A", "Description": "HEART HOLDER", "Quantity": 6, "InvoiceDate": "2025-01-10 10:00", "UnitPrice": 2.5, "CustomerID": "12345", "Country": "United Kingdom"},
        # Cancellation invoice
        {"InvoiceNo": "C536366", "StockCode": "85123A", "Description": "HEART HOLDER", "Quantity": -2, "InvoiceDate": "2025-01-10 11:00", "UnitPrice": 2.5, "CustomerID": "12345", "Country": "United Kingdom"},
        # Missing CustomerID
        {"InvoiceNo": "536367", "StockCode": "71053", "Description": "LANTERN", "Quantity": 3, "InvoiceDate": "2025-01-11 09:00", "UnitPrice": 3.0, "CustomerID": None, "Country": "United Kingdom"},
        # Zero UnitPrice
        {"InvoiceNo": "536368", "StockCode": "71053", "Description": "LANTERN", "Quantity": 2, "InvoiceDate": "2025-01-11 09:30", "UnitPrice": 0.0, "CustomerID": "12346", "Country": "France"},
        # Missing Description (should be kept and filled)
        {"InvoiceNo": "536369", "StockCode": "22752", "Description": None, "Quantity": 4, "InvoiceDate": "2025-01-12 14:00", "UnitPrice": 5.0, "CustomerID": "12347", "Country": "Germany"},
    ])

    cleaned, summary = clean_transactions(raw)

    assert summary["raw_rows"] == 6
    assert summary["duplicate_rows_removed"] == 1
    assert summary["cancellation_rows_removed"] == 1
    assert summary["missing_customer_id_removed"] == 1
    assert summary["zero_or_negative_price_removed"] == 1
    assert summary["missing_description_filled"] == 1
    assert summary["cleaned_rows"] == 2
    assert set(cleaned["CustomerID"]) == {"12345", "12347"}
    assert "UNKNOWN PRODUCT" in set(cleaned["Description"])
    assert cleaned["TotalPrice"].sum() == 15.0 + 20.0


def test_schema_normalization_and_validation():
    df = pd.DataFrame(columns=["invoice_no", "stock_code", "description", "quantity", "invoice_date", "unit_price", "customer_id", "country"])
    norm = normalize_columns(df)
    valid, missing = validate_schema(norm)
    assert valid is True
    assert missing == []
