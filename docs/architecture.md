# System & AWS Cloud Architecture

## Overview

Nexgile–EduSage v2.0 upgrades the modular monolith to a cloud-native **Amazon EKS + RDS PostgreSQL (pgvector) + Amazon S3 + AWS Bedrock + ElastiCache Redis** architecture with strict network isolation and least-privilege IAM.

```mermaid
flowchart TB
    Users[Students / Reviewers / Admins / Counselors] -->|HTTPS 443| ALB[AWS Application Load Balancer\nACM TLS + WAF]
    ALB --> FE[EKS Frontend Pods\nUnprivileged Nginx :8080]
    FE -->|/api/v1/*| BE[EKS Backend Pods\nFastAPI + Uvicorn :8000]
    BE -->|SSL 5432 private subnet| RDS[(Amazon RDS PostgreSQL 16\n+ pgvector HNSW)]
    BE -->|6379 private subnet| REDIS[(ElastiCache Redis)]
    BE -->|Pod Identity IAM| S3[(Amazon S3\nPrivate SSE-AES256)]
    BE -->|Pod Identity IAM| BEDROCK[AWS Bedrock\nClaude Converse + Titan v2]
    BE -->|Pod Identity IAM| SM[AWS Secrets Manager]
    BE -->|/metrics| PROM[Prometheus & Grafana]
    EKS[Amazon EKS Cluster Logs] --> CW[Amazon CloudWatch]
```

## Network Tiers

- **Public Subnets:** Application Load Balancer and NAT Gateways only.
- **Private App Subnets:** EKS worker nodes running frontend & backend pods.
- **Isolated DB Subnets:** RDS PostgreSQL (`publicly_accessible = false`), no internet route.
