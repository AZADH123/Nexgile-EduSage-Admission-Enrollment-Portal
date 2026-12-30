# PostgreSQL 16 & pgvector Database Architecture

## Connection & Pooling

- Driver: **SQLAlchemy 2.0 + Psycopg 3** (`postgresql+psycopg://...`).
- Pool settings configured via env vars: `DB_POOL_SIZE`, `DB_MAX_OVERFLOW`, `DB_POOL_TIMEOUT`, `DB_POOL_RECYCLE`, `DB_SSL_MODE=require`.
- Production RDS uses `manage_master_user_password = true` (stored automatically in AWS Secrets Manager) and `rds.force_ssl = 1`.

## pgvector RAG Embeddings

Migration `0002_pgvector_embeddings.py` enables `CREATE EXTENSION IF NOT EXISTS vector` and creates `knowledge_embeddings` with an **HNSW cosine similarity index** (`m=16, ef_construction=64`, `vector(1024)` for Amazon Titan Text Embeddings v2).

## Migration Commands (Windows PowerShell)

```powershell
cd backend
.venv\Scripts\activate
alembic upgrade head
alembic current
```

## Production Migration Rule

Never auto-drop tables or run migrations on app container startup in production. Production migrations run as a controlled one-off Kubernetes Job (`infrastructure/k8s/base/migration-job.yaml`) inside `production-deploy.yml` **before** rolling out updated pods.
