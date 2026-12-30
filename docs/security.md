# Security & Secret Management

## Core Controls

- **Zero static AWS keys:** GitHub Actions uses OIDC; EKS pods use Pod Identity / IRSA.
- **AWS Secrets Manager:** RDS master credentials managed automatically; app secrets synced via External Secrets Operator (`ExternalSecret` manifest — zero secret values in Git).
- **Private Data Plane:** RDS PostgreSQL & Redis sit in isolated private subnets with security group rules allowing access strictly from EKS worker nodes.
- **Private S3 Documents:** `block_public_access = true`, TLS-only bucket policy, SSE-AES256 encryption, short-lived presigned URLs.
- **Non-Root Containers:** Backend runs as UID `10001` under `tini`; frontend Nginx runs as UID `101` (`nginx`) on port `8080`.
- **Vulnerability Scanning:** Trivy scans images & repo; ECR enables `scan_on_push = true`.
- **Human-in-the-Loop AI:** Automated ML/Bedrock models never finalize admission decisions without explicit human approval (`human_approved: true`).
- **PII-Free Logging:** Bedrock logging records trace ID, latency, and token counts only — never student essays or credentials.
