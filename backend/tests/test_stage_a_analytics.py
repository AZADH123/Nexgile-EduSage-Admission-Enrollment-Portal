"""Stage A Analytics, Reporting, Cohorts, Forecasting, Scenarios & Export Tests."""

import io
import zipfile

from fastapi.testclient import TestClient

from tests.conftest import auth_header


def test_stage_a_rbac_blocks_students(client: TestClient) -> None:
    student_h = auth_header(client, "student@test.edu")
    assert client.get("/api/v1/analytics/operational", headers=student_h).status_code == 403
    assert client.get("/api/v1/analytics/funnel", headers=student_h).status_code == 403
    assert client.get("/api/v1/analytics/cohorts", headers=student_h).status_code == 403
    assert client.get("/api/v1/analytics/export?dataset=applications&format=csv", headers=student_h).status_code == 403


def test_stage_a_full_analytics_and_exports(client: TestClient) -> None:
    admin_h = auth_header(client, "admin@test.edu")
    student_h = auth_header(client, "student@test.edu")

    # Seed one real application so trends & funnel reflect actual DB records
    prog_id = client.get("/api/v1/programs").json()["items"][0]["id"]
    cycle_id = client.get("/api/v1/institutions/cycles").json()[0]["id"]
    app_res = client.post(
        "/api/v1/applications",
        headers=student_h,
        json={"program_id": prog_id, "cycle_id": cycle_id, "personal_statement": "Interested in AI research and analytics."},
    )
    assert app_res.status_code == 201

    # Overview returns real YYYY-MM trend bucket
    overview = client.get("/api/v1/analytics/overview", headers=admin_h)
    assert overview.status_code == 200
    trends = overview.json()["trends"]
    assert len(trends) == 1
    assert trends[0]["applications"] == 1

    # Operational metrics
    op = client.get("/api/v1/analytics/operational", headers=admin_h)
    assert op.status_code == 200
    assert "documents" in op.json() and "reviews" in op.json()

    # Funnel
    funnel = client.get("/api/v1/analytics/funnel", headers=admin_h)
    assert funnel.status_code == 200
    assert len(funnel.json()["stages"]) == 6

    # Cohort CRUD + duplicate protection
    cohort = client.post(
        "/api/v1/analytics/cohorts",
        headers=admin_h,
        json={
            "name": "Fall 2027 Cohort",
            "code": "F27-COH",
            "cycle_id": cycle_id,
            "academic_year": "2026-2027",
            "target_applications": 100,
            "target_enrollments": 40,
            "target_yield_pct": 40.0,
            "budget_allocation": 150000.0,
        },
    )
    assert cohort.status_code == 201
    assert cohort.json()["actual_applications"] == 1
    assert client.post(
        "/api/v1/analytics/cohorts",
        headers=admin_h,
        json={"name": "Fall 2027 Cohort", "code": "F27-COH", "academic_year": "2026-2027"},
    ).status_code == 409

    # Forecast persistence (always advisory)
    fc = client.post(
        "/api/v1/analytics/forecasts",
        headers=admin_h,
        json={"name": "Growth Scenario", "application_growth_pct": 25.0, "yield_rate_delta_pct": 5.0},
    )
    assert fc.status_code == 201
    assert fc.json()["human_review_required"] is True
    assert len(client.get("/api/v1/analytics/forecasts", headers=admin_h).json()) == 1

    # Capacity & budget scenario simulation
    scen = client.post(
        "/api/v1/analytics/scenarios",
        headers=admin_h,
        json={"tuition_change_pct": 5, "aid_budget_change_pct": 10, "yield_delta_pct": 5, "capacity_change_pct": 10},
    )
    assert scen.status_code == 200
    assert scen.json()["human_review_required"] is True

    # Saved report & schedule lifecycle
    rep = client.post(
        "/api/v1/analytics/reports",
        headers=admin_h,
        json={"name": "Weekly Exec Snapshot", "report_type": "EXECUTIVE", "is_shared": True},
    )
    assert rep.status_code == 201
    rep_id = rep.json()["id"]

    sched = client.post(
        "/api/v1/analytics/schedules",
        headers=admin_h,
        json={"saved_report_id": rep_id, "frequency": "WEEKLY", "export_format": "PDF", "recipients": ["dean@test.edu"]},
    )
    assert sched.status_code == 201
    assert client.get("/api/v1/analytics/schedules", headers=admin_h).status_code == 200

    # Real CSV export
    csv_resp = client.get("/api/v1/analytics/export?dataset=applications&format=csv", headers=admin_h)
    assert csv_resp.status_code == 200
    assert "Application #" in csv_resp.text

    # Real OOXML Excel (.xlsx) export
    xlsx_resp = client.get("/api/v1/analytics/export?dataset=programs&format=excel", headers=admin_h)
    assert xlsx_resp.status_code == 200
    with zipfile.ZipFile(io.BytesIO(xlsx_resp.content)) as zf:
        assert "xl/worksheets/sheet1.xml" in zf.namelist()

    # Real PDF 1.4 export
    pdf_resp = client.get("/api/v1/analytics/export?dataset=applications&format=pdf", headers=admin_h)
    assert pdf_resp.status_code == 200
    assert pdf_resp.content.startswith(b"%PDF-1.4")

    # Cleanup saved report cascades schedule
    assert client.delete(f"/api/v1/analytics/reports/{rep_id}", headers=admin_h).status_code == 200
    assert client.get("/api/v1/analytics/schedules", headers=admin_h).json() == []
