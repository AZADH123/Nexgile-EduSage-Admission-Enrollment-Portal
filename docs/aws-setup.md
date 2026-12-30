# AWS Infrastructure & IAM Setup

## Prerequisites

- AWS CLI v2 configured with a valid account (`aws sts get-caller-identity`).
- Terraform >= 1.10.0 (`winget install HashiCorp.Terraform`).
- Bootstrap an encrypted S3 bucket for remote Terraform state before running `terraform init`.

## Provisioning Development (requires approval for billable resources)

```powershell
cd infrastructure\terraform\environments\development
terraform init
terraform fmt -check -recursive
terraform validate
terraform plan -out=dev.tfplan
# Only after reviewing cost & approving:
terraform apply dev.tfplan
```

## GitHub OIDC Trust

Terraform module `modules/iam` provisions the GitHub OIDC provider (`token.actions.githubusercontent.com`) and `github-actions` role restricted to `AZADH123/Nexgile-EduSage-Admission-Enrollment-Portal`. Add `AWS_GITHUB_ACTIONS_ROLE_ARN` as a GitHub Repository/Environment Secret — never commit AWS access keys.

## AWS Bedrock Model Access

In the AWS Console → **Amazon Bedrock → Model access**, enable:
1. Anthropic Claude 3.5 Sonnet (`anthropic.claude-3-5-sonnet-20240620-v1:0`)
2. Amazon Titan Text Embeddings v2 (`amazon.titan-embed-text-v2:0`)
