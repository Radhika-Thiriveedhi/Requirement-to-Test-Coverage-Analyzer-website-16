"""Direct service verification tests for PDF, Excel, and CSV report outputs."""

from services.export_verifier import verify_binary_export_signature, verify_csv_export_formula_hygiene


def test_generated_reports_verify_cleanly(app_factory):
    client = app_factory("repexp").test_client()
    client.post("/projects/create", data={"code": "REP-1", "name": "Report Suite"})
    client.post("/requirements/add", data={"req_code": "R1", "title": "Invoice tax audit", "description": "Validate tax line totals"})
    pdf = client.post("/reports/generate", data={"format": "pdf", "download_now": "1"})
    xlsx = client.post("/reports/generate", data={"format": "excel", "download_now": "1"})
    csv_r = client.post("/reports/generate", data={"format": "csv_gaps", "download_now": "1"})
    assert verify_binary_export_signature(pdf.data, "pdf") is True
    assert verify_binary_export_signature(xlsx.data, "excel") is True
    assert verify_csv_export_formula_hygiene(csv_r.data.decode("utf-8"))["valid"] is True


def test_csv_matrix_export_download(app_factory):
    client = app_factory("repcsv").test_client()
    client.post("/projects/create", data={"code": "REP-2", "name": "Matrix Suite"})
    client.post("/requirements/add", data={"req_code": "R1", "title": "Cart summary", "description": "Show subtotal accurately"})
    res = client.post("/reports/generate", data={"format": "csv_matrix", "download_now": "1"})
    assert res.status_code == 200 and b"R1" in res.data


def test_reports_hub_records_generated_pdf(app_factory):
    client = app_factory("rephub").test_client()
    client.post("/projects/create", data={"code": "RH-1", "name": "Hub Check"})
    client.post("/reports/generate", data={"format": "pdf"})
    hub = client.get("/reports")
    assert hub.status_code == 200 and b"PDF" in hub.data


def test_unknown_report_format_handled(app_factory):
    client = app_factory("repbad").test_client()
    client.post("/projects/create", data={"code": "RB-1", "name": "Bad Format"})
    resp = client.post("/reports/generate", data={"format": "unknown_fmt"}, follow_redirects=True)
    assert resp.status_code == 200
