# Nexgile–EduSage: AI-Powered Admission & Enrollment Management Portal

![React](https://img.shields.io/badge/Frontend-React_18_+_Vite_+_TypeScript-0d9488?style=flat-square)
![FastAPI](https://img.shields.io/badge/Backend-FastAPI_+_SQLAlchemy_2.0-102a43?style=flat-square)
![PostgreSQL](https://img.shields.io/badge/Database-PostgreSQL_16_+_pgvector-336791?style=flat-square)
![Alembic](https://img.shields.io/badge/Migrations-Alembic_0002-0f766e?style=flat-square)
![Tests](https://img.shields.io/badge/Tests-Pytest_7%2F7_%7C_Vitest_6%2F6-16a34a?style=flat-square)

An enterprise-grade, full-stack Admission and Enrollment Management Platform built with **React + Vite + TypeScript + Tailwind CSS + Material UI** and **Python 3.12 + FastAPI + SQLAlchemy 2.0 + Alembic + Psycopg 3 + PostgreSQL 16 (`pgvector`)**.

The platform centralizes student recruitment, applications, document verification with OCR abstraction, holistic academic reviews, human-approved admission decisions, CRM & communications, campus/virtual events with QR check-in, financial aid & scholarships, **Stage A enterprise analytics & reporting (CSV / Excel `.xlsx` / PDF exports, cohorts, forecasting, scenarios, saved reports & schedules)**, transparent ML predictions, and a RAG-powered AI Admissions Assistant.

---

## Table of Contents

1. [Business Objectives](#1-business-objectives)
2. [Functional Modules & Dashboards](#2-functional-modules--dashboards)
3. [Technology Stack](#3-technology-stack)
4. [System Architecture](#4-system-architecture)
5. [Database Architecture](#5-database-architecture)
6. [Entity-Relationship (ER) Diagrams](#6-entity-relationship-er-diagrams)
7. [Complete Table Reference (41 Tables)](#7-complete-table-reference-41-tables)
8. [Application Lifecycle Workflow](#8-application-lifecycle-workflow)
9. [Project Folder Structure](#9-project-folder-structure)
10. [API Documentation](#10-api-documentation)
11. [Demo Accounts & Authentication](#11-demo-accounts--authentication)
12. [Running in VS Code (Windows PowerShell)](#12-running-in-vs-code-windows-powershell)
13. [Environment Configuration](#13-environment-configuration)
14. [Automated Testing](#14-automated-testing)
15. [Documentation & Persistent Memory](#15-documentation--persistent-memory)
16. [Troubleshooting](#16-troubleshooting)
17. [License](#17-license)

---

## 1. Business Objectives

- Unify the complete student lifecycle from initial prospect inquiry to enrolled cohort.
- Replace fragmented spreadsheets with a normalized, indexed **PostgreSQL 16** relational database.
- Guarantee **human-in-the-loop AI governance**: ML scores, forecasts, and RAG responses are strictly advisory; final admission decisions require explicit human approval (`human_approved: true`).
- Support **offline / basic mode** without external OpenAI, Gemini, or AWS Bedrock credentials while keeping modular provider interfaces ready for cloud upgrades.

---

## 2. Functional Modules & Dashboards

| Module | Key Capabilities |
| :--- | :--- |
| **A. Centralized Applications** | Registration/login, student profile & completion tracking, auto GPA calculation from transcripts, multi-program applications with dynamic forms, draft save/resume, state-machine validation, fee status, document uploads to persistent disk, OCR extraction, verification, missing-document alerts. |
| **B. Review, Decisions & Enrollment** | Reviewer directory, configurable weighted rubrics, assignments, COI declaration & recusal, scoring & comments, committee voting, human-approved decisions, waitlist rank, appeals, admission letter generation, offer acceptance, deposit tracking, enrollment confirmation. |
| **C. CRM, Engagement & AI Assistant** | Inquiries & leads, heuristic lead scoring, counselor assignment, Email/SMS provider interface & history, advising appointments, RAG AI chatbot citing institutional docs + live DB context, automatic escalation of sensitive/low-confidence chats to human counselors. |
| **D. Recruitment, Marketing & Events** | Campaigns with budgets & targets, public landing page lead capture, conversion funnel analytics, campus/virtual events, registration with unique QR-code tokens, QR check-in console, attendance tracking. |
| **E. Financial Aid, Analytics & Reporting (Stage A)** | Scholarships, eligibility criteria, student applications, need verification, awards, appeals, **real PostgreSQL date-grouped trends**, operational KPIs, enrollment funnel, **cohort comparisons**, **advisory enrollment forecasts**, **capacity & budget scenario simulator**, **saved reports & schedules**, and real **CSV / OOXML Excel (`.xlsx`) / PDF 1.4** exports. |

**6 Role-Based Frontend Portals:** Student Portal, Admission Admin Dashboard (including Reports & Forecasts), Faculty Reviewer Workspace, Counselor CRM, Financial Aid Portal, and Recruitment & Events Dashboard.

---

## 3. Technology Stack

- **Frontend:** React 18, Vite 6, TypeScript, Tailwind CSS, Material UI, React Router DOM, Axios, TanStack Query, React Hook Form, Zod, Recharts, Lucide React.
- **Backend:** Python 3.12+, FastAPI, Pydantic v2, SQLAlchemy 2.0, Alembic, Psycopg 3 (`psycopg[binary]`), Uvicorn, JWT (`python-jose`), Argon2 (`argon2-cffi`), `python-multipart`.
- **Database:** PostgreSQL 16 (`pgvector/pgvector:pg16`, port `5432`) with `pgvector 1.0.0` extension + pgAdmin 4 (`dpage/pgadmin4`, port `5050`).
- **AI / ML:** Scikit-learn, NumPy, TF-IDF cosine RAG retriever (offline default), `boto3`, `langchain`, `langchain-aws`, `langgraph` (ready for AWS Bedrock / OpenAI / Gemini).
- **DevOps & Testing:** Docker, Docker Compose, Nginx, GitHub Actions, Pytest, FastAPI TestClient, Vitest, React Testing Library.

---

## 4. System Architecture

![Nexgile–EduSage Architecture Flow](./project_pictures/EduSage_visual_flow.gif)

```mermaid
flowchart LR
    U["Users (6 Role Portals)"] --> FE["React 18 + Vite + TS\nTailwind / MUI (:5173)"]
    FE -->|"/api/v1/* (JWT Bearer)"| API["FastAPI Backend\nUvicorn (:8000)"]
    API --> SVC["Services Layer\nAuth / Academic / Apps / Reporting / ML / RAG"]
    SVC --> PG[("PostgreSQL 16\n+ pgvector 1.0.0 (:5432)")]
    SVC --> FS["Persistent Uploads\n(Metadata only in DB)"]
    SVC --> EXT["Modular Providers\nOCR / Email / SMS / Bedrock / OpenAI / Gemini"]
    PGA["pgAdmin 4 (:5050)"] --> PG
```

---

## 5. Database Architecture

### Design Principles

1. **Normalized 3NF Relational Schema:** 41 SQLAlchemy 2.0 ORM tables organized into 8 cohesive domains (`auth`, `academic`, `application`, `review`, `crm`, `financial`, `engagement`, `analytics`).
2. **Referential Integrity & Deletion Policies:**
   - Explicit foreign keys across every relationship.
   - `CASCADE` for tightly owned child rows (e.g., `application_answers`, `documents`, `review_scores`, `report_schedules`).
   - `RESTRICT` on critical academic references (`applications.program_id`, `applications.cycle_id`) and audit authorship fields.
   - `SET NULL` on optional associations (`cohorts.cycle_id`, `leads.assigned_counselor_id`, `audit_logs.actor_id`).
3. **Zero Binary Blobs in Database:** Uploaded transcripts, recommendation letters, certificates, and IDs are persisted to local/object storage. PostgreSQL stores only metadata, MIME type, byte size, OCR text, and relative `stored_path`.
4. **Vector-Ready (`pgvector 1.0.0`):** `pgvector` is installed and active in the PostgreSQL 16 container to power semantic RAG retrieval over institutional knowledge documents.
5. **Auditability & Security:** Immutable `audit_logs` track registrations, logins, status transitions, document verification, human-approved decisions, cohort/forecast creation, and report exports. Password hashes use **Argon2id** and are never exposed in API responses.
6. **Non-Destructive Alembic Migrations:**
   - `0001_initial_schema` — Creates all 37 core application tables with indexes, unique constraints, and enums.
   - `0002_stage_a_analytics` — Adds `cohorts`, `enrollment_forecasts`, `saved_reports`, and `report_schedules` without modifying or dropping existing data.
7. **Persistent Docker Storage:** PostgreSQL data lives in named volume `edusage_postgres_data` and pgAdmin state in `edusage_pgadmin_data`. Never run `docker compose down -v`.

---

## 6. Entity-Relationship (ER) Diagrams

Split by domain for clear readability in GitHub and VS Code Markdown Preview.

### 6.1 Auth, RBAC & Academic Hierarchy

```mermaid
erDiagram
    USERS ||--o{ USER_ROLES : "has"
    ROLES ||--o{ USER_ROLES : "assigned to"
    USERS ||--o| STUDENTS : "student profile"
    USERS ||--o| REVIEWERS : "reviewer profile"
    USERS ||--o{ PASSWORD_RESET_TOKENS : "requests"
    USERS ||--o{ AUDIT_LOGS : "performs"

    INSTITUTIONS ||--o{ DEPARTMENTS : "contains"
    INSTITUTIONS ||--o{ ADMISSION_CYCLES : "runs"
    DEPARTMENTS ||--o{ PROGRAMS : "offers"
    DEPARTMENTS ||--o{ REVIEWERS : "employs"
    STUDENTS ||--o{ TRANSCRIPTS : "has courses"

    USERS {
        int id PK
        string email UK
        string password_hash
        bool is_active
    }
    ROLES {
        int id PK
        string name UK
    }
    STUDENTS {
        int id PK
        int user_id FK
        string student_number UK
        float calculated_gpa
    }
    PROGRAMS {
        int id PK
        int department_id FK
        string code
        decimal tuition_fee
        float min_gpa
    }
    ADMISSION_CYCLES {
        int id PK
        int institution_id FK
        string code
        date application_deadline
    }
```

### 6.2 Applications, Documents, Reviews, Decisions & Enrollment

```mermaid
erDiagram
    STUDENTS ||--o{ APPLICATIONS : "submits"
    PROGRAMS ||--o{ APPLICATIONS : "receives"
    ADMISSION_CYCLES ||--o{ APPLICATIONS : "scopes"

    APPLICATIONS ||--o{ APPLICATION_ANSWERS : "dynamic form"
    APPLICATIONS ||--o{ DOCUMENTS : "attaches"
    DOCUMENTS ||--o{ DOCUMENT_VERIFICATIONS : "verified by"

    APPLICATIONS ||--o{ REVIEW_ASSIGNMENTS : "assigned for review"
    REVIEWERS ||--o{ REVIEW_ASSIGNMENTS : "evaluates"
    ADMISSION_RUBRICS ||--o{ REVIEW_ASSIGNMENTS : "scores using"
    REVIEW_ASSIGNMENTS ||--o{ REVIEW_SCORES : "criteria scores"
    REVIEW_ASSIGNMENTS ||--o{ REVIEW_COMMENTS : "notes"

    APPLICATIONS ||--o{ COMMITTEE_VOTES : "voted on"
    APPLICATIONS ||--o| ADMISSION_DECISIONS : "decided by"
    APPLICATIONS ||--o{ APPEALS : "appealed via"
    APPLICATIONS ||--o| ENROLLMENT_RECORDS : "converts to"

    APPLICATIONS {
        int id PK
        string application_number UK
        int student_id FK
        int program_id FK
        int cycle_id FK
        enum status
        enum fee_status
    }
    DOCUMENTS {
        int id PK
        int application_id FK
        enum document_type
        string stored_path
        enum verification_status
    }
    REVIEW_ASSIGNMENTS {
        int id PK
        int application_id FK
        int reviewer_id FK
        float weighted_total_score
        bool conflict_of_interest_declared
    }
    ADMISSION_DECISIONS {
        int id PK
        int application_id FK
        enum decision
        bool human_approved
        int waitlist_rank
    }
    ENROLLMENT_RECORDS {
        int id PK
        int application_id FK
        string enrollment_number UK
        enum deposit_status
        decimal net_tuition_due
    }
```

### 6.3 CRM, Recruitment, Events & Financial Aid

```mermaid
erDiagram
    PROGRAMS ||--o{ CAMPAIGNS : "promoted by"
    CAMPAIGNS ||--o{ LEADS : "captures"
    PROGRAMS ||--o{ LEADS : "interest in"
    USERS ||--o{ LEADS : "assigned counselor"
    LEADS ||--o{ COMMUNICATIONS : "logged outreach"
    LEADS ||--o{ APPOINTMENTS : "scheduled for"
    USERS ||--o{ APPOINTMENTS : "counselor or student"

    CAMPAIGNS ||--o{ EVENTS : "hosts"
    PROGRAMS ||--o{ EVENTS : "features"
    EVENTS ||--o{ EVENT_REGISTRATIONS : "tracks"
    LEADS ||--o{ EVENT_REGISTRATIONS : "attends"

    PROGRAMS ||--o{ SCHOLARSHIPS : "eligible for"
    SCHOLARSHIPS ||--o{ SCHOLARSHIP_APPLICATIONS : "receives"
    STUDENTS ||--o{ SCHOLARSHIP_APPLICATIONS : "applies"
    APPLICATIONS ||--o{ SCHOLARSHIP_APPLICATIONS : "linked to"
    SCHOLARSHIP_APPLICATIONS ||--o| FINANCIAL_AID_AWARDS : "granted"

    LEADS {
        int id PK
        string email
        int campaign_id FK
        enum status
        float lead_score
    }
    EVENT_REGISTRATIONS {
        int id PK
        int event_id FK
        string qr_code_token UK
        bool checked_in
    }
    SCHOLARSHIPS {
        int id PK
        string code UK
        string category
        decimal amount
        float min_gpa
    }
    FINANCIAL_AID_AWARDS {
        int id PK
        int scholarship_application_id FK
        decimal awarded_amount
        string status
    }
```

### 6.4 Engagement, RAG AI & Stage A Analytics / Reporting

```mermaid
erDiagram
    USERS ||--o{ NOTIFICATIONS : "receives"
    USERS ||--o{ CHAT_CONVERSATIONS : "starts"
    CHAT_CONVERSATIONS ||--o{ CHAT_MESSAGES : "contains"

    ADMISSION_CYCLES ||--o{ COHORTS : "tracks target"
    PROGRAMS ||--o{ ENROLLMENT_FORECASTS : "forecasted for"
    ADMISSION_CYCLES ||--o{ ENROLLMENT_FORECASTS : "cycle scope"
    USERS ||--o{ ENROLLMENT_FORECASTS : "created by"

    USERS ||--o{ SAVED_REPORTS : "owns"
    SAVED_REPORTS ||--o{ REPORT_SCHEDULES : "delivers via"

    KNOWLEDGE_DOCUMENTS {
        int id PK
        string title UK
        string category
        string source_reference
    }
    COHORTS {
        int id PK
        string code UK
        int cycle_id FK
        int target_enrollments
        decimal budget_allocation
    }
    ENROLLMENT_FORECASTS {
        int id PK
        int projected_enrolled
        float projected_yield_pct
        decimal projected_net_tuition
    }
    SAVED_REPORTS {
        int id PK
        int owner_id FK
        string report_type
        bool is_shared
    }
    REPORT_SCHEDULES {
        int id PK
        int saved_report_id FK
        string frequency
        string export_format
    }
```

---

## 7. Complete Table Reference (41 Tables)

| Domain | Tables | Key Constraints & Indexes |
| :--- | :--- | :--- |
| **Auth & Audit (5)** | `users`, `roles`, `user_roles`, `password_reset_tokens`, `audit_logs` | Unique `users.email`, `roles.name`, `(user_id, role_id)`, `token`; indexed `(entity_type, entity_id)`, `actor_id`. |
| **Academic (6)** | `institutions`, `departments`, `programs`, `admission_cycles`, `students`, `transcripts` | Unique `institutions.code`, `(institution_id, code)`, `(department_id, code)`, `students.user_id`, `students.student_number`; indexed `degree_level`, `application_deadline`. |
| **Applications (4)** | `applications`, `application_answers`, `documents`, `document_verifications` | Unique `application_number`, `(student_id, program_id, cycle_id)`, `(application_id, field_key)`; indexed `status`, `(program_id, cycle_id)`, `verification_status`. |
| **Review & Decisions (9)** | `reviewers`, `admission_rubrics`, `review_assignments`, `review_scores`, `review_comments`, `committee_votes`, `admission_decisions`, `appeals`, `enrollment_records` | Unique `(application_id, reviewer_id)`, `(assignment_id, criterion_key)`, `(application_id, voter_id)`, `admission_decisions.application_id`, `enrollment_records.enrollment_number`. |
| **CRM & Events (6)** | `campaigns`, `leads`, `communications`, `appointments`, `events`, `event_registrations` | Unique `campaigns.slug`, `(event_id, attendee_email)`, `qr_code_token`; indexed `leads.status`, `assigned_counselor_id`, `(counselor_id, scheduled_at)`. |
| **Financial Aid (3)** | `scholarships`, `scholarship_applications`, `financial_aid_awards` | Unique `scholarships.code`, `(scholarship_id, student_id)`, `financial_aid_awards.scholarship_application_id`; indexed `scholarship_applications.status`. |
| **Engagement & RAG (4)** | `notifications`, `chat_conversations`, `chat_messages`, `knowledge_documents` | Unique `knowledge_documents.title`; indexed `(user_id, is_read)`, `knowledge_documents.category`. |
| **Stage A Analytics (4)** | `cohorts`, `enrollment_forecasts`, `saved_reports`, `report_schedules` | Unique `cohorts.code`, `cohorts.name`; indexed `academic_year`, `(program_id, cycle_id)`, `(owner_id, is_shared)`, `(is_active, next_run_at)`. |

*(Plus Alembic system table `alembic_version` — 42 total relations in PostgreSQL.)*

---

## 8. Application Lifecycle Workflow

Valid state transitions enforced server-side in `backend/app/services/application_service.py`:

```text
DRAFT → SUBMITTED → DOCUMENT_VERIFICATION → UNDER_REVIEW → COMMITTEE_REVIEW → DECISION_PENDING
  → ACCEPTED → ENROLLED
  → WAITLISTED → ACCEPTED | REJECTED
  → REJECTED → (via approved appeal) DECISION_PENDING
  → WITHDRAWN
```

---

## 9. Project Folder Structure

```text
Nexgile-EduSage-Admission-Enrollment-Portal/
├── .github/workflows/ci.yml
├── .env.example
├── docker-compose.yml              # PostgreSQL 16 (pgvector) + pgAdmin 4
├── README.md
├── project_pictures/               # Architecture GIF & UI screenshots
├── docs/                           # Persistent AI agent development memory
│   ├── AI_AGENT_DEVELOPMENT_LOG.md
│   ├── REQUIREMENTS_TRACEABILITY.md
│   ├── ARCHITECTURE.md
│   ├── DATA_DICTIONARY.md
│   ├── SECURITY_AND_PRIVACY.md
│   └── prompts/
├── backend/
│   ├── Dockerfile
│   ├── alembic.ini
│   ├── requirements.txt
│   ├── pytest.ini
│   ├── alembic/versions/
│   │   ├── 0001_initial_schema.py
│   │   └── 0002_stage_a_analytics_reporting.py
│   ├── uploads/                    # Persistent local document storage
│   ├── tests/                      # Pytest suite (7/7 passing)
│   └── app/
│       ├── main.py
│       ├── core/                   # Config, DB engine, JWT/Argon2, exceptions
│       ├── models/                 # 41 SQLAlchemy 2.0 ORM models
│       ├── schemas/                # Pydantic v2 validation schemas
│       ├── api/routes/             # 19 REST routers under /api/v1
│       ├── services/               # Business logic, reporting, ML, RAG
│       ├── integrations/           # Storage, OCR, Email, SMS providers
│       └── scripts/                # init_db.py & idempotent seed.py
└── frontend/
    ├── Dockerfile
    ├── nginx.conf
    ├── package.json
    └── src/
        ├── api/client.ts           # Axios client + JWT refresh interceptor
        ├── context/                # AuthContext & ToastContext
        ├── components/             # Layout, UI primitives, ChatbotDrawer
        ├── types/index.ts
        ├── test/                   # Vitest + RTL suite (6/6 passing)
        └── pages/
            ├── LandingPage.tsx
            ├── AuthPages.tsx
            ├── student/            # 5 pages
            ├── admin/              # AdminDashboard, AdminAnalyticsPage, Applications, Management
            ├── reviewer/
            ├── counselor/
            ├── financial/
            └── recruitment/
```

---

## 10. API Documentation

- **Swagger UI:** http://127.0.0.1:8000/docs
- **ReDoc:** http://127.0.0.1:8000/redoc
- **OpenAPI JSON:** http://127.0.0.1:8000/openapi.json

Base prefix: `/api/v1`

Routers: `/auth`, `/users`, `/students`, `/institutions`, `/programs`, `/applications`, `/documents`, `/reviews`, `/admissions`, `/enrollments`, `/leads`, `/communications`, `/appointments`, `/events`, `/scholarships`, `/financial-aid`, `/analytics` (including `/operational`, `/funnel`, `/cohorts`, `/forecasts`, `/scenarios`, `/reports`, `/schedules`, `/export?dataset=...&format=csv|excel|pdf`), `/chat`, `/notifications`.

---

## 11. Demo Accounts & Authentication

Password for all seeded demo accounts: **`DemoPassword123!`**

| Role | Email | Default Portal |
| :--- | :--- | :--- |
| Super Admin | `superadmin@edusage.edu` | `/admin` |
| Institution Admin | `admin@edusage.edu` | `/admin` & `/admin/analytics` |
| Admission Officer | `officer@edusage.edu` | `/admin` |
| Faculty Reviewer | `reviewer@edusage.edu` | `/reviewer` |
| Counselor | `counselor@edusage.edu` | `/counselor` |
| Financial Aid Officer | `finaid@edusage.edu` | `/financial-aid` |
| Recruitment Manager | `recruiter@edusage.edu` | `/recruitment` |
| Student | `student@edusage.edu` | `/student` |

---

## 12. Running in VS Code (Windows PowerShell)

1. Open `E:\Nexgile-EduSage-Admission-Enrollment-Portal` in **VS Code**.
2. **Terminal 1 — Start PostgreSQL 16 + pgAdmin 4:**
   ```powershell
   docker compose up -d
   docker compose ps
   ```
   *(Never run `docker compose down -v` — it deletes your persistent PostgreSQL data volume.)*
3. **Terminal 2 — Start FastAPI Backend:**
   ```powershell
   cd backend
   .\.venv\Scripts\Activate.ps1
   alembic upgrade head
   python -m app.scripts.seed
   uvicorn app.main:app --reload --host 127.0.0.1 --port 8000
   ```
4. **Terminal 3 — Start React + Vite Frontend:**
   ```powershell
   cd frontend
   npm run dev
   ```
5. Open **http://localhost:5173** (Frontend), **http://127.0.0.1:8000/docs** (API Docs), or **http://localhost:5050** (pgAdmin 4).

---

## 13. Environment Configuration

Copy `.env.example` to `.env` if setting up a fresh clone:

```powershell
Copy-Item .env.example .env
```

Never commit `.env`. Key variables: `DATABASE_URL` (`postgresql+psycopg://...`), `POSTGRES_PASSWORD`, `PGADMIN_PASSWORD`, `SECRET_KEY`, `AI_PROVIDER`, `OPENAI_API_KEY`, `GEMINI_API_KEY`, `OCR_PROVIDER`.

---

## 14. Automated Testing

```powershell
# Backend (Pytest)
cd backend
.\.venv\Scripts\pytest.exe -v

# Frontend (TypeScript + Vitest + Build)
cd frontend
npx tsc --noEmit
npm test
npm run build
```

---

## 15. Documentation & Persistent Memory

- [docs/AI_AGENT_DEVELOPMENT_LOG.md](./docs/AI_AGENT_DEVELOPMENT_LOG.md) — Append-only development history
- [docs/REQUIREMENTS_TRACEABILITY.md](./docs/REQUIREMENTS_TRACEABILITY.md) — Live status matrix (`TESTED` / `IN_PROGRESS` / `NOT_STARTED`)
- [docs/ARCHITECTURE.md](./docs/ARCHITECTURE.md) — Stack & layer conventions
- [docs/DATA_DICTIONARY.md](./docs/DATA_DICTIONARY.md) — Stage A column-level definitions
- [docs/SECURITY_AND_PRIVACY.md](./docs/SECURITY_AND_PRIVACY.md) — RBAC, FERPA, audit & AI governance controls

---

## 16. Troubleshooting

- **`Activate.ps1` blocked by ExecutionPolicy:** Run `.\.venv\Scripts\uvicorn.exe app.main:app --reload` directly, or run `Set-ExecutionPolicy -Scope CurrentUser RemoteSigned` once.
- **PostgreSQL connection refused:** Ensure Docker Desktop is running and `docker compose ps` shows `edusage-postgres` as `healthy`.
- **Inspecting DB tables in CLI:**
  ```powershell
  docker exec edusage-postgres psql -U edusage_app -d nexgile_edusage -c "\dt"
  ```

---

## 17. License

MIT License — developed for institutional admission and enrollment management.
