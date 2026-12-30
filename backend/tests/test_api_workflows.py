"""Comprehensive end-to-end backend tests for Nexgile-EduSage."""

from datetime import datetime, timedelta, timezone
import io

from fastapi.testclient import TestClient

from tests.conftest import auth_header


def test_health_and_openapi(client: TestClient) -> None:
    res = client.get("/health")
    assert res.status_code == 200
    assert res.json()["status"] == "healthy"
    assert client.get("/openapi.json").status_code == 200


def test_registration_login_and_validation(client: TestClient) -> None:
    # Weak password rejected by Pydantic v2 validator
    weak = client.post(
        "/api/v1/auth/register",
        json={"email": "new@test.edu", "password": "short", "first_name": "New", "last_name": "Student"},
    )
    assert weak.status_code == 422

    # Valid student registration
    ok = client.post(
        "/api/v1/auth/register",
        json={"email": "new@test.edu", "password": "StrongPass1!", "first_name": "New", "last_name": "Student", "phone": "+1-555-1234"},
    )
    assert ok.status_code == 201
    data = ok.json()
    assert "access_token" in data
    assert "password_hash" not in data["user"]
    assert "STUDENT" in data["user"]["roles"]

    # Current user endpoint
    me = client.get("/api/v1/auth/me", headers={"Authorization": f"Bearer {data['access_token']}"})
    assert me.status_code == 200
    assert me.json()["email"] == "new@test.edu"


def test_student_transcript_gpa_calculation(client: TestClient) -> None:
    headers = auth_header(client, "student@test.edu")
    profile = client.get("/api/v1/students/me", headers=headers).json()
    sid = profile["id"]

    client.post(
        f"/api/v1/students/{sid}/transcripts",
        headers=headers,
        json={"institution_name": "MIT", "term": "Fall 2025", "course_name": "AI", "credits": 4, "grade_letter": "A"},
    )
    client.post(
        f"/api/v1/students/{sid}/transcripts",
        headers=headers,
        json={"institution_name": "MIT", "term": "Fall 2025", "course_name": "Systems", "credits": 4, "grade_letter": "B"},
    )
    updated = client.get("/api/v1/students/me", headers=headers).json()
    assert updated["calculated_gpa"] == 3.5


def test_full_application_document_review_decision_enrollment_workflow(client: TestClient) -> None:
    student_h = auth_header(client, "student@test.edu")
    other_h = auth_header(client, "other@test.edu")
    admin_h = auth_header(client, "admin@test.edu")
    rev_h = auth_header(client, "rev@test.edu")

    prog_id = client.get("/api/v1/programs").json()["items"][0]["id"]
    cycle_id = client.get("/api/v1/institutions/cycles").json()[0]["id"]

    # 1. Create DRAFT application
    create_res = client.post(
        "/api/v1/applications",
        headers=student_h,
        json={
            "program_id": prog_id,
            "cycle_id": cycle_id,
            "personal_statement": "I am passionate about building trustworthy AI systems for higher education.",
        },
    )
    assert create_res.status_code == 201, create_res.text
    app_id = create_res.json()["id"]
    assert create_res.json()["status"] == "DRAFT"

    # Student isolation: other student cannot read
    assert client.get(f"/api/v1/applications/{app_id}", headers=other_h).status_code == 403

    # Duplicate application prevented
    dup = client.post("/api/v1/applications", headers=student_h, json={"program_id": prog_id, "cycle_id": cycle_id})
    assert dup.status_code == 409

    # 2. Invalid state transition rejected (DRAFT -> ACCEPTED)
    bad_tx = client.post(f"/api/v1/applications/{app_id}/transition", headers=admin_h, json={"status": "ACCEPTED"})
    assert bad_tx.status_code == 422

    # 3. Upload document + OCR extraction + verification
    upload_res = client.post(
        "/api/v1/documents/upload",
        headers=student_h,
        data={"application_id": str(app_id), "document_type": "TRANSCRIPT"},
        files={"file": ("transcript.txt", io.BytesIO(b"Official Transcript GPA 3.8"), "text/plain")},
    )
    assert upload_res.status_code == 201, upload_res.text
    doc_id = upload_res.json()["id"]
    assert "GPA 3.8" in upload_res.json()["ocr_extracted_text"]

    verify_res = client.post(
        f"/api/v1/documents/{doc_id}/verify",
        headers=admin_h,
        json={"status": "VERIFIED", "notes": "Transcript verified."},
    )
    assert verify_res.status_code == 200
    assert verify_res.json()["verification_status"] == "VERIFIED"

    # 4. Submit application & pay fee
    sub = client.post(f"/api/v1/applications/{app_id}/submit", headers=student_h)
    assert sub.status_code == 200
    assert sub.json()["status"] == "SUBMITTED"

    fee = client.post(f"/api/v1/applications/{app_id}/fee", headers=student_h, json={"fee_status": "PAID"})
    assert fee.status_code == 200
    assert fee.json()["fee_status"] == "PAID"

    # 5. Assign reviewer & submit weighted score
    reviewer_id = client.get("/api/v1/reviews/reviewers", headers=admin_h).json()[0]["id"]
    assign = client.post(
        "/api/v1/reviews/assignments",
        headers=admin_h,
        json={"application_id": app_id, "reviewer_id": reviewer_id},
    )
    assert assign.status_code == 201
    assignment_id = assign.json()["id"]

    # Score > max_score rejected by Pydantic
    bad_score = client.post(
        "/api/v1/reviews/submit",
        headers=rev_h,
        json={
            "assignment_id": assignment_id,
            "scores": [{"criterion_key": "academics", "criterion_label": "Academics", "score": 12, "max_score": 10, "weight": 100}],
            "recommendation": "ADMIT",
        },
    )
    assert bad_score.status_code == 422

    # Valid review submission
    good_rev = client.post(
        "/api/v1/reviews/submit",
        headers=rev_h,
        json={
            "assignment_id": assignment_id,
            "scores": [
                {"criterion_key": "academics", "criterion_label": "Academics", "score": 9, "max_score": 10, "weight": 50},
                {"criterion_key": "fit", "criterion_label": "Fit", "score": 8, "max_score": 10, "weight": 50},
            ],
            "recommendation": "STRONG_ADMIT",
            "comment": "Exceptional applicant.",
        },
    )
    assert good_rev.status_code == 200
    assert good_rev.json()["weighted_total_score"] == 85.0

    # 6. Human approval enforced on admission decisions
    no_human = client.post(
        "/api/v1/admissions/decisions",
        headers=admin_h,
        json={"application_id": app_id, "decision": "ACCEPTED", "human_approved": False},
    )
    assert no_human.status_code == 422

    dec = client.post(
        "/api/v1/admissions/decisions",
        headers=admin_h,
        json={"application_id": app_id, "decision": "ACCEPTED", "human_approved": True, "rationale": "Committee approved."},
    )
    assert dec.status_code == 201
    decision_id = dec.json()["id"]
    assert "Congratulations" in dec.json()["admission_letter_content"]

    # 7. Student accepts offer & pays enrollment deposit
    resp = client.post(f"/api/v1/admissions/decisions/{decision_id}/respond", headers=student_h, json={"accept": True})
    assert resp.status_code == 200
    assert resp.json()["offer_accepted"] is True

    enrollments = client.get("/api/v1/enrollments", headers=student_h).json()
    assert len(enrollments) == 1
    enr_id = enrollments[0]["id"]

    paid = client.patch(f"/api/v1/enrollments/{enr_id}", headers=student_h, json={"deposit_status": "PAID"})
    assert paid.status_code == 200
    assert paid.json()["registration_status"] == "ENROLLED"


def test_crm_events_financial_aid_analytics_and_rag(client: TestClient) -> None:
    admin_h = auth_header(client, "admin@test.edu")
    student_h = auth_header(client, "student@test.edu")
    finaid_h = auth_header(client, "finaid@test.edu")
    rec_h = auth_header(client, "recruiter@test.edu")

    # Public lead capture
    lead = client.post(
        "/api/v1/leads/capture",
        json={"first_name": "Alex", "last_name": "Rivera", "email": "alex@example.com", "gpa_estimate": 3.8, "source": "Referral"},
    )
    assert lead.status_code == 201
    assert lead.json()["lead_score"] >= 70

    # Event + registration + QR check-in
    start = datetime.now(timezone.utc) + timedelta(days=5)
    ev = client.post(
        "/api/v1/events",
        headers=rec_h,
        json={"title": "AI Webinar", "event_type": "VIRTUAL", "start_time": start.isoformat(), "end_time": (start + timedelta(hours=1)).isoformat(), "capacity": 50},
    )
    assert ev.status_code == 201
    ev_id = ev.json()["id"]

    reg = client.post(f"/api/v1/events/{ev_id}/register", json={"attendee_name": "Alex", "attendee_email": "alex@example.com"})
    assert reg.status_code == 201
    qr = reg.json()["qr_code_token"]

    chk = client.post(f"/api/v1/events/{ev_id}/check-in", headers=rec_h, json={"qr_code_token": qr})
    assert chk.status_code == 200
    assert chk.json()["checked_in"] is True

    # Scholarship application & award
    schol_id = client.get("/api/v1/scholarships").json()[0]["id"]
    sapp = client.post(
        "/api/v1/scholarships/applications",
        headers=student_h,
        json={"scholarship_id": schol_id, "essay": "Passionate scholar.", "household_income": 50000},
    )
    assert sapp.status_code == 201
    award = client.post(
        "/api/v1/financial-aid/awards",
        headers=finaid_h,
        json={"scholarship_application_id": sapp.json()["id"], "awarded_amount": 8000, "award_type": "SCHOLARSHIP"},
    )
    assert award.status_code == 201
    assert client.get("/api/v1/financial-aid/summary", headers=finaid_h).json()["total_awarded"] == 8000.0

    # Analytics & ML predictions
    assert client.get("/api/v1/analytics/overview", headers=admin_h).status_code == 200
    ml = client.get("/api/v1/analytics/ml-predictions", headers=admin_h)
    assert ml.status_code == 200
    assert "governance_notice" in ml.json()

    # RAG Chatbot + citation + sensitive escalation
    rag = client.post("/api/v1/chat/ask", headers=student_h, json={"message": "What is the Fall 2027 deadline?"})
    assert rag.status_code == 200
    assert "March 15" in rag.json()["content"]
    assert len(rag.json()["sources"]) >= 1

    esc = client.post("/api/v1/chat/ask", headers=student_h, json={"message": "I need help with a visa rejection emergency"})
    assert esc.status_code == 200
    assert esc.json()["escalated"] is True
