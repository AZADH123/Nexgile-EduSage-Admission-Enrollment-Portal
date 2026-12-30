# Amazon EKS Deployment Guide

## Namespaces

- `nexgile-development` (1 replica default, `development-<sha>` images)
- `nexgile-production` (2+ replicas, HPA 2–10 backend / 2–6 frontend, PDB `minAvailable: 1`, immutable `production-<version>` tags)

## Connect kubectl (Windows PowerShell)

```powershell
aws eks update-kubeconfig --region us-east-1 --name nexgile-edusage-development-eks
kubectl apply -f infrastructure\k8s\namespaces.yaml
kubectl apply -k infrastructure\k8s\overlays\development
kubectl -n nexgile-development get pods,svc,ingress,hpa,pdb
```

## Probes & Autoscaling

- Backend exposes `/health/startup`, `/health/live`, `/health/ready` (checks DB + pgvector), and `/metrics` (Prometheus).
- Frontend Nginx listens unprivileged on port `8080` and exposes `/healthz`.

## Rollback

```powershell
kubectl -n nexgile-production rollout undo deployment/edusage-backend
kubectl -n nexgile-production rollout undo deployment/edusage-frontend
kubectl -n nexgile-production rollout status deployment/edusage-backend
```
