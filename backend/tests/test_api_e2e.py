import io
from fastapi.testclient import TestClient
from app.main import app


def test_full_api_endpoints_e2e():
    with TestClient(app) as client:
        # Health
        r = client.get("/api/health")
        assert r.status_code == 200
        assert r.json()["dataset_loaded"] is True

        # Data status & preview
        r = client.get("/api/data/status")
        assert r.status_code == 200
        assert r.json()["metadata"]["is_demo"] is True

        r = client.get("/api/data/preview?limit=10")
        assert r.status_code == 200
        assert len(r.json()["rows"]) == 10

        # Overview + filters
        r = client.get("/api/overview")
        assert r.status_code == 200
        assert r.json()["kpis"]["total_revenue"] > 0

        r = client.get("/api/overview?country=United%20Kingdom")
        assert r.status_code == 200
        assert r.json()["kpis"]["total_orders"] > 0

        # Customers & export
        r = client.get("/api/customers?limit=15")
        assert r.status_code == 200
        assert len(r.json()["customers"]) == 15

        r = client.get("/api/customers/export")
        assert r.status_code == 200
        assert "CustomerID" in r.text

        # RFM & export
        r = client.get("/api/rfm?n_clusters=5")
        assert r.status_code == 200
        assert r.json()["chosen_k"] == 5

        r = client.get("/api/rfm/export")
        assert r.status_code == 200
        assert "customer_id" in r.text

        # Cohorts & export
        r = client.get("/api/cohorts")
        assert r.status_code == 200
        assert r.json()["total_cohorts"] >= 1

        r = client.get("/api/cohorts/export")
        assert r.status_code == 200
        assert "Cohort" in r.text

        # CLV & export
        r = client.get("/api/clv?horizon_months=12")
        assert r.status_code == 200
        assert r.json()["summary"]["total_historical_clv"] > 0

        r = client.get("/api/clv/export")
        assert r.status_code == 200
        assert "predicted_clv_12m" in r.text

        # Churn & export
        r = client.get("/api/churn?inactivity_threshold=90")
        assert r.status_code == 200
        assert len(r.json()["models_comparison"]) == 3

        r = client.get("/api/churn/export")
        assert r.status_code == 200
        assert "churn_risk_probability" in r.text

        # Stats
        r = client.get("/api/stats")
        assert r.status_code == 200
        assert len(r.json()["hypothesis_tests"]) >= 4

        # AI Assistant & Briefing
        r = client.post("/api/ai/ask", json={"question": "Which customer segment generates the highest revenue?"})
        assert r.status_code == 200
        assert len(r.json()["answer"]) > 20

        r = client.get("/api/ai/briefing")
        assert r.status_code == 200
        assert "executive_summary" in r.json()

        # Executive PDF
        r = client.get("/api/reports/executive-pdf")
        assert r.status_code == 200
        assert r.headers["content-type"] == "application/pdf"
        assert r.content[:4] == b"%PDF"

        # CSV Upload validation & reload demo
        csv_content = (
            "InvoiceNo,StockCode,Description,Quantity,InvoiceDate,UnitPrice,CustomerID,Country\n"
            "500001,A1,Widget A,3,2025-01-10 10:00,10.0,1001,United Kingdom\n"
            "500002,A2,Widget B,2,2025-02-15 11:00,15.0,1001,United Kingdom\n"
            "500003,A1,Widget A,5,2025-03-10 12:00,10.0,1002,Germany\n"
            "500004,A3,Widget C,1,2025-04-05 14:00,25.0,1003,France\n"
            "500005,A2,Widget B,4,2025-05-05 15:00,15.0,1004,Spain\n"
            "500006,A1,Widget A,2,2025-06-05 16:00,10.0,1005,United Kingdom\n"
        )
        r = client.post(
            "/api/data/upload",
            files={"file": ("sample_test.csv", io.BytesIO(csv_content.encode("utf-8")), "text/csv")},
        )
        assert r.status_code == 200
        assert r.json()["metadata"]["is_demo"] is False
        assert r.json()["metadata"]["cleaned_rows"] == 6

        # Restore labeled demo dataset
        r = client.post("/api/data/load-demo")
        assert r.status_code == 200
        assert r.json()["metadata"]["is_demo"] is True
