# Requirements Traceability Matrix

Statuses: `NOT_STARTED` | `IN_PROGRESS` | `IMPLEMENTED` | `TESTED` | `BLOCKED`

| ID | Area | Requirement | Status | Notes / Evidence |
| :--- | :--- | :--- | :--- | :--- |
| CORE-01 | Auth & RBAC | JWT + Argon2id + 8 roles + protected routes | TESTED | `routes/auth.py`, `api/deps.py`, Pytest |
| CORE-02 | Database | PostgreSQL 16 + pgvector 1.0.0 + Alembic + pgAdmin 4 | TESTED | Live `edusage-postgres` healthy, 38+ tables |
| CORE-03 | Module A | Applications, dynamic forms, GPA, docs, OCR, state machine | TESTED | Pytest workflow suite |
| CORE-04 | Module B | Reviews, rubrics, COI, committee vote, human-approved decisions | TESTED | Pytest workflow suite |
| CORE-05 | Module C | CRM leads, comms, appointments, RAG assistant + escalation | TESTED | Pytest workflow suite |
| CORE-06 | Module D | Campaigns, lead capture, events, QR check-in | TESTED | Pytest workflow suite |
| CORE-07 | Module E | Scholarships, aid verification, awards, appeals | TESTED | Pytest workflow suite |
| A-01 | Stage A | Executive dashboard (real PostgreSQL data & real date trends) | TESTED | Replaced synthetic trends; verified live PG + Pytest |
| A-02 | Stage A | Operational dashboard (SLA, backlog, fees, missing docs) | TESTED | `/api/v1/analytics/operational` + live PG smoke |
| A-03 | Stage A | Application → Enrollment funnel | TESTED | `/api/v1/analytics/funnel` + live PG smoke |
| A-04 | Stage A | Cohort comparisons (`cohorts` table) | TESTED | Migration `0002` + Pytest CRUD/conflict |
| A-05 | Stage A | Enrollment forecasting (`enrollment_forecasts` table) | TESTED | Migration `0002` + Pytest (`human_review_required=true`) |
| A-06 | Stage A | Capacity & budget scenario modeling | TESTED | `/api/v1/analytics/scenarios` + Pytest |
| A-07 | Stage A | Saved reports (`saved_reports` table) | TESTED | Migration `0002` + Pytest + UI |
| A-08 | Stage A | Report scheduling & sharing (`report_schedules` table) | TESTED | Migration `0002` + Pytest cascade delete + UI |
| A-09 | Stage A | CSV, Excel (`.xlsx`), and PDF exports | TESTED | Verified CSV header, valid `.xlsx` zip, `%PDF-1.4` |
| B-01 | Stage B | Provider adapters (SIS, CRM, LMS, billing, payments, etc.) | NOT_STARTED | Planned next |
| B-02 | Stage B | Webhooks, JSON/XML/CSV import/export, reconciliation, retry queue | NOT_STARTED | Planned next |
| C-01 | Stage C | Domain model audit extensions (Household, Requirement, Waiver, etc.) | NOT_STARTED | Planned |
| D-01 | Stage D | Institution/dept segregation, FERPA consent/retention, bulk ops | NOT_STARTED | Planned |
| D-02 | Stage D | Human-in-the-loop AI enforcement (no auto admission decisions) | TESTED | `AdmissionDecisionCreate.human_approved` validator |
