# Troubleshooting Guide

## Local Docker Engine Not Running
Start **Docker Desktop** and verify with:
```powershell
docker info --format '{{.ServerVersion}}'
```

## Invalid AWS Credentials (`InvalidClientTokenId`)
Re-authenticate using SSO or refreshed credentials:
```powershell
aws configure sso
aws sts get-caller-identity
```

## PostgreSQL / pgvector Connection Errors
- Ensure `postgres` container is healthy (`docker compose ps`).
- Confirm `DATABASE_URL` uses `postgresql+psycopg://`.
- Verify extension: `docker exec edusage-postgres psql -U edusage_app -d nexgile_edusage -c "SELECT extversion FROM pg_extension WHERE extname='vector';"`

## Alembic Migration Job Fails on EKS
```powershell
kubectl -n nexgile-production logs job/edusage-db-migrate
```
Fix the migration or secret config before re-running deployment; existing pods remain serving during failed pre-rollout jobs.
