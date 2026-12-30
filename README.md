# Nexgile–EduSage: AI-Powered Admission & Enrollment Management Portal

An enterprise-grade, full-stack Admission and Enrollment Management Platform built with **React + Vite + TypeScript + Tailwind CSS + Material UI** and **Python 3.12 + FastAPI + SQLAlchemy 2.0 + Alembic + Pydantic v2 + SQLite**.

The platform centralizes student recruitment, applications, document verification with OCR abstraction, holistic academic reviews, human-approved admission decisions, CRM & communications, campus/virtual events with QR check-in, financial aid & scholarships, executive analytics, transparent ML predictions, and a RAG-powered AI Admissions Assistant.

---

## Table of Contents

1. [Business Objectives](#1-business-objectives)
2. [Functional Modules](#2-functional-modules)
3. [Technology Stack](#3-technology-stack)
4. [System Architecture](#4-system-architecture)
5. [Project Folder Structure](#5-project-folder-structure)
6. [Database Schema Overview](#6-database-schema-overview)
7. [API Documentation](#7-api-documentation)
8. [Demo Accounts & Authentication Workflow](#8-demo-accounts--authentication-workflow)
9. [Application Lifecycle Workflow](#9-application-lifecycle-workflow)
10. [Local Development Setup (Windows PowerShell)](#10-local-development-setup-windows-powershell)
11. [Environment Configuration](#11-environment-configuration)
12. [Docker & Docker Compose Setup](#12-docker--docker-compose-setup)
13. [API Testing Examples](#13-api-testing-examples)
14. [Automated Testing](#14-automated-testing)
15. [Troubleshooting](#15-troubleshooting)
16. [License](#16-license)

---

## 1. Business Objectives

- Unify the full student lifecycle from initial inquiry to enrolled cohort.
- Eliminate fragmented spreadsheets and manual status tracking.
- Guarantee **human-in-the-loop governance**: ML models provide transparent advisory signals, while final admission decisions strictly require authorized human approval.
- Work cleanly in **offline / basic mode** without requiring external OpenAI, Gemini, or SMTP credentials, while keeping provider interfaces modular for cloud upgrades.

---

## 2. Functional Modules

| Module | Key Capabilities |
| :--- | :--- |
| **A. Centralized Application Management** | Registration/login, student profile & completion tracking, auto GPA calculator from transcripts, multiple program applications with dynamic forms, draft save/resume, state-machine transitions, fee status, document uploads to persistent disk, OCR extraction, verification, missing-document alerts. |
| **B. Review, Decisions & Enrollment** | Reviewer directory, configurable weighted rubrics, assignments, COI declaration & recusal, scoring & comments, committee voting, human-approved decisions, waitlist rank, appeals, admission letter generation, offer acceptance, deposit tracking, enrollment confirmation. |
| **C. CRM, Engagement & Virtual Assistant** | Inquiries & leads, heuristic lead scoring, counselor assignment, Email/SMS provider interface & history, advising appointments, RAG AI chatbot citing institutional documents + live DB status, automatic escalation of sensitive/low-confidence chats to human counselors. |
| **D. Recruitment, Marketing & Events** | Campaigns with budgets & targets, public landing page lead capture, conversion funnel analytics, campus/virtual events, registration with unique QR-code tokens, QR check-in console, attendance tracking. |
| **E. Financial Aid & Analytics** | Scholarships, eligibility criteria, student applications, need verification, awards, appeals, tuition projections, Recharts executive analytics, scikit-learn ML predictions (yield, retention risk, lead conversion, waitlist movement, scholarship matching). |

---

## 3. Technology Stack

- **Frontend:** React 18, Vite, TypeScript, Tailwind CSS, Material UI, React Router DOM, Axios, TanStack Query, React Hook Form, Zod, Recharts, Lucide React.
- **Backend:** Python 3.12+, FastAPI, Pydantic v2, SQLAlchemy 2.0, Alembic, Uvicorn, JWT (`python-jose`), Argon2 (`argon2-cffi`), `python-multipart`.
- **Database:** SQLite (`backend/data/nexgile_edusage.db`) with `PRAGMA foreign_keys=ON` and WAL mode. Swap `DATABASE_URL` to PostgreSQL without rewriting business logic.
- **AI / ML:** scikit-learn, NumPy, TF-IDF cosine RAG retriever (offline default); optional `backend/requirements-ai.txt` adds XGBoost, LangChain, LangGraph, OpenAI, Gemini, BGE Sentence Transformers, Tesseract OCR, and `psycopg`.
- **DevOps & Testing:** Docker, Docker Compose, Nginx, GitHub Actions, Pytest, FastAPI TestClient, Vitest, React Testing Library.

---

## 4. System Architecture

![Nexgile–EduSage Architecture Flow](./project_pictures/EduSage_visual_flow.gif)

```mermaid
flowchart LR
    U[Users: Student / Admin / Reviewer / Counselor / FinAid / Recruiter] --> FE[React + Vite SPA\nNginx :3000]
    FE -->|/api/v1/*| API[FastAPI Backend\nUvicorn :8000]
    API --> SVC[Services Layer\nAuth / Academic / App / ML / RAG]
    SVC --> DB[(SQLite DB\n/data/nexgile_edusage.db)]
    SVC --> FS[(Persistent Uploads\n/uploads)]
    SVC --> EXT[Modular Providers\nOCR / Email / SMS / OpenAI / Gemini]
```

---

## 5. Project Folder Structure

```text
Nexgile-EduSage-Admission-Enrollment-Portal/
├── .github/workflows/ci.yml
├── .env.example
├── .dockerignore
├── .gitignore
├── docker-compose.yml
├── README.md
├── backend/
│   ├── Dockerfile
│   ├── .dockerignore
│   ├── alembic.ini
│   ├── requirements.txt
│   ├── requirements-ai.txt
│   ├── alembic/
│   │   ├── env.py
│   │   ├── script.py.mako
│   │   └── versions/0001_initial_schema.py
│   ├── data/                  # Persistent SQLite database directory
│   ├── uploads/               # Persistent uploaded documents directory
│   ├── tests/                 # Pytest end-to-end API & workflow tests
│   └── app/
│       ├── main.py            # FastAPI entrypoint
│       ├── core/              # Config, DB engine, JWT/Argon2, exceptions, logging
│       ├── models/            # 37 normalized SQLAlchemy 2.0 ORM models
│       ├── schemas/           # Pydantic v2 validation schemas
│       ├── api/               # Deps (RBAC) + 19 REST routers under /api/v1
│       ├── services/          # Business logic, ML predictions, RAG chatbot
│       ├── integrations/      # Storage, OCR, Email, SMS provider interfaces
│       └── scripts/           # init_db.py & idempotent seed.py
└── frontend/
    ├── Dockerfile
    ├── nginx.conf
    ├── package.json
    ├── vite.config.ts
    └── src/
        ├── api/client.ts      # Axios client + JWT refresh interceptor
        ├── context/           # AuthContext & ToastContext
        ├── components/        # Layout, UI primitives, ChatbotDrawer
        ├── types/index.ts     # Shared TypeScript interfaces
        ├── test/              # Vitest + React Testing Library suite
        └── pages/
            ├── LandingPage.tsx
            ├── AuthPages.tsx
            ├── student/       # Student Portal (5 pages)
            ├── admin/         # Admin Analytics, Decisions & Management
            ├── reviewer/      # Faculty Reviewer Workspace
            ├── counselor/     # Counselor CRM & Escalated Chats
            ├── financial/     # Financial Aid Dashboard
            └── recruitment/   # Recruitment Campaigns & QR Events
```

---

## 6. Database Schema Overview

Includes all 31 required entities plus 6 supporting entities (`PasswordResetToken`, `AdmissionRubric`, `CommitteeVote`, `Appeal`, `Campaign`, `KnowledgeDocument`):

- **Auth & Audit:** `users`, `roles`, `user_roles`, `password_reset_tokens`, `audit_logs`
- **Academic:** `institutions`, `departments`, `programs`, `admission_cycles`, `students`, `transcripts`
- **Applications:** `applications`, `application_answers`, `documents`, `document_verifications`
- **Review & Decisions:** `reviewers`, `admission_rubrics`, `review_assignments`, `review_scores`, `review_comments`, `committee_votes`, `admission_decisions`, `appeals`, `enrollment_records`
- **CRM & Events:** `campaigns`, `leads`, `communications`, `appointments`, `events`, `event_registrations`
- **Financial Aid:** `scholarships`, `scholarship_applications`, `financial_aid_awards`
- **Engagement & RAG:** `notifications`, `chat_conversations`, `chat_messages`, `knowledge_documents`

Uploaded binary files are **never** stored inside SQLite — only metadata and relative disk paths are stored.

---

## 7. API Documentation

Once the backend is running:
- **Swagger UI:** http://localhost:8000/docs
- **ReDoc:** http://localhost:8000/redoc
- **OpenAPI JSON:** http://localhost:8000/openapi.json

Base prefix: `/api/v1`

Routers: `/auth`, `/users`, `/students`, `/institutions`, `/programs`, `/applications`, `/documents`, `/reviews`, `/admissions`, `/enrollments`, `/leads`, `/communications`, `/appointments`, `/events`, `/scholarships`, `/financial-aid`, `/analytics`, `/chat`, `/notifications`.

---

## 8. Demo Accounts & Authentication Workflow

Password for all seeded demo accounts: **`DemoPassword123!`**

| Role | Email | Default Portal |
| :--- | :--- | :--- |
| Super Admin | `superadmin@edusage.edu` | `/admin` |
| Institution Admin | `admin@edusage.edu` | `/admin` |
| Admission Officer | `officer@edusage.edu` | `/admin` |
| Faculty Reviewer | `reviewer@edusage.edu` | `/reviewer` |
| Counselor | `counselor@edusage.edu` | `/counselor` |
| Financial Aid Officer | `finaid@edusage.edu` | `/financial-aid` |
| Recruitment Manager | `recruiter@edusage.edu` | `/recruitment` |
| Student | `student@edusage.edu` | `/student` |

---

## 9. Application Lifecycle Workflow

Valid state transitions enforced server-side:

```text
DRAFT → SUBMITTED → DOCUMENT_VERIFICATION → UNDER_REVIEW → COMMITTEE_REVIEW → DECISION_PENDING
  → ACCEPTED → ENROLLED
  → WAITLISTED → ACCEPTED | REJECTED
  → REJECTED → (via approved appeal) DECISION_PENDING
  → WITHDRAWN
```

---

## 10. Local Development Setup (Windows PowerShell)

### Backend Setup

```powershell
cd backend
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
alembic upgrade head
python -m app.scripts.seed
uvicorn app.main:app --reload
```

Backend runs at `http://127.0.0.1:8000`.

### Frontend Setup

Open a second PowerShell window:

```powershell
cd frontend
npm install
npm run dev
```

Frontend runs at `http://localhost:5173`. Vite proxies `/api` to `http://127.0.0.1:8000`.

---

## 11. Environment Configuration

Copy `.env.example` to `.env` if you want to customize settings:

```powershell
Copy-Item .env.example .env
```

Optional upgrades:
- Set `DATABASE_URL=postgresql+psycopg://user:pass@host:5432/edusage` to switch to PostgreSQL.
- Set `AI_PROVIDER=openai` with `OPENAI_API_KEY` or `AI_PROVIDER=gemini` with `GEMINI_API_KEY`.
- Set `OCR_PROVIDER=tesseract` after installing `backend/requirements-ai.txt`.

---

## 12. Docker & Docker Compose Setup

Build and start both containers:

```powershell
docker compose up --build -d
```

Check container status and health:

```powershell
docker compose ps
```

Inspect logs:

```powershell
docker compose logs -f backend
docker compose logs -f frontend
```

Stop containers (**without** removing persistent SQLite & upload volumes):

```powershell
docker compose down
```

> **Persistence Guarantee:** Named volumes `edusage_db_data` (`/app/data`) and `edusage_uploads` (`/app/uploads`) preserve the SQLite database and uploaded documents across restarts and `docker compose down`. Avoid passing `-v` unless you intentionally want to wipe all persisted data.

Docker URLs:
- **Frontend Portal:** http://localhost:3000
- **Backend API & Docs:** http://localhost:8000/docs

---

## 13. API Testing Examples

```powershell
# Health check
Invoke-RestMethod http://localhost:8000/health

# Login and get JWT token
$body = @{ email = "student@edusage.edu"; password = "DemoPassword123!" } | ConvertTo-Json
$auth = Invoke-RestMethod -Method Post -Uri http://localhost:8000/api/v1/auth/login -ContentType "application/json" -Body $body
$headers = @{ Authorization = "Bearer $($auth.access_token)" }

# Fetch authenticated student profile
Invoke-RestMethod -Uri http://localhost:8000/api/v1/students/me -Headers $headers

# Ask the RAG AI Assistant
$q = @{ message = "What are the Fall 2027 deadlines and scholarships?" } | ConvertTo-Json
Invoke-RestMethod -Method Post -Uri http://localhost:8000/api/v1/chat/ask -ContentType "application/json" -Headers $headers -Body $q
```

---

## 14. Automated Testing

### Backend (Pytest)

```powershell
cd backend
.venv\Scripts\activate
pytest -v
```

### Frontend (Vitest + React Testing Library)

```powershell
cd frontend
npm test
npm run build
```

---

## 15. Troubleshooting

- **`alembic: command not found`:** Make sure `.venv\Scripts\activate` was run in the current PowerShell session.
- **Port 8000 or 3000 already in use:** Stop the conflicting local process or remap the host port in `docker-compose.yml`.
- **ExecutionPolicy error on PowerShell:** Run `Set-ExecutionPolicy -Scope CurrentUser RemoteSigned` once, or invoke `.venv\Scripts\python.exe` directly.
- **Re-seeding a fresh database:** Delete `backend/data/nexgile_edusage.db`, then re-run `alembic upgrade head` and `python -m app.scripts.seed`.

---

## 16. License

MIT License — developed for institutional admission and enrollment management.
