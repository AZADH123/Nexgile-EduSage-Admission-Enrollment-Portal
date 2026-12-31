# Security & Privacy Controls

- **Database Protection:** PostgreSQL 16 is active with persistent volume `edusage_postgres_data`. Never run `docker compose down -v` or destructive schema drops.
- **Secrets Hygiene:** `.env` is gitignored and never committed. No hardcoded secrets in source code.
- **RBAC Enforcement:** Every analytics, reporting, forecast, schedule, and export endpoint enforces backend role checks (`INSTITUTION_ADMIN`, `ADMISSION_OFFICER`, `RECRUITMENT_MANAGER`, `COUNSELOR`, `FINANCIAL_AID_OFFICER`, `SUPER_ADMIN`). Students cannot access institutional reports or exports.
- **Audit Logging:** Report creation, forecast generation, cohort creation, and bulk/data exports record entries in `audit_logs`.
- **AI Governance:** All enrollment forecasts and ML signals include `human_review_required: true` and transparent assumptions. Automated models never make final admission decisions.
- **FERPA Awareness:** Exports contain only authorized operational fields — never password hashes, reset tokens, or internal security tokens.
