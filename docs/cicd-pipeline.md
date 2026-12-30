# GitHub Actions CI/CD Pipeline

## Branch Strategy

- `main`: Production releases (protected, requires PR review + passing checks).
- `development`: Integration & staging auto-deployment.
- `feature/backend`: FastAPI, PostgreSQL, pgvector, S3, Bedrock.
- `feature/frontend`: React + Vite + TypeScript UI.
- `deployment`: Docker, Kubernetes, Terraform, CI/CD.

## Workflows (`.github/workflows/`)

| Workflow | Trigger | Actions |
| :--- | :--- | :--- |
| `backend-ci.yml` | PR / push (`backend/**`) | Ruff lint, import check, Alembic upgrade, Pytest, Docker build check |
| `frontend-ci.yml` | PR / push (`frontend/**`) | TypeScript `tsc --noEmit`, Vitest, Vite build, Docker build check |
| `docker-build.yml` | Reusable (`workflow_call`) | GitHub OIDC → ECR login → build → Trivy CRITICAL scan → push immutable tag |
| `development-deploy.yml` | Push to `development` | Build/push `development-<sha>` → EKS rollout → readiness smoke test |
| `production-deploy.yml` | Release published / manual | Requires `production` environment approval → migration Job → rollout → smoke test → auto-rollback on failure |
| `security-scan.yml` | PR / push | Trivy filesystem scan + Terraform `fmt` & `validate` |
