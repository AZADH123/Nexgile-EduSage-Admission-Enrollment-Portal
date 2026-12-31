# Nexgile-EduSage Architecture Overview

## Active Runtime Stack (`main` branch)

- **Frontend:** React 18, Vite 6, TypeScript, Tailwind CSS, Material UI, React Router DOM, Axios, TanStack Query, React Hook Form, Zod, Recharts, Lucide React.
- **Backend:** Python 3.12, FastAPI, Pydantic v2, SQLAlchemy 2.0, Alembic, Psycopg 3, JWT + Argon2id.
- **Database:** PostgreSQL 16 (`pgvector/pgvector:pg16`, port `5432`, persistent volume `edusage_postgres_data`) + pgAdmin 4 (port `5050`).
- **AI / ML:** Scikit-learn, NumPy, TF-IDF RAG fallback, `boto3` + `langchain` + `langchain-aws` + `langgraph` installed for Bedrock/OpenAI/Gemini upgrade.

## Layered Backend Pattern

`api/routes/*` (thin HTTP + RBAC + Pydantic validation) → `services/*` (business logic, state machines, analytics, reporting, exports, ML, RAG) → `models/*` (SQLAlchemy 2.0 ORM) → PostgreSQL 16 (`DATABASE_URL`).

## Governance Principle

All ML predictions, forecasts, and RAG responses are strictly advisory decision-support tools. Final admission decisions require explicit `human_approved: true` confirmation by an authorized human role.
