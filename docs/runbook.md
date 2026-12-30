# Production Operations Runbook

## Daily Health Verification

```powershell
kubectl -n nexgile-production get pods,hpa,pdb
kubectl -n nexgile-production exec deploy/edusage-backend -- curl -fsS http://127.0.0.1:8000/health/ready
```

## Monitoring Targets

- **API Latency & Errors:** Grafana panels fed by `/metrics` (`edusage_http_request_duration_seconds_*`, `edusage_http_requests_total`).
- **AI / Bedrock Health:** Monitor `edusage_ai_requests_total` and `edusage_ai_throttled_total`.
- **Database Health:** Amazon RDS Performance Insights + CloudWatch Logs (`postgresql`, `upgrade`).
- **Cluster Logs:** CloudWatch log group `/aws/eks/nexgile-edusage-production-eks/cluster`.

## Emergency Rollback Procedure

```powershell
kubectl -n nexgile-production rollout history deployment/edusage-backend
kubectl -n nexgile-production rollout undo deployment/edusage-backend
kubectl -n nexgile-production rollout undo deployment/edusage-frontend
```

## Database Point-in-Time Recovery (RDS)
Use AWS RDS Console → **Restore to point in time** (30-day retention in production), swap secret `DATABASE_URL` to the restored instance endpoint, and perform a rolling restart of `edusage-backend`.
