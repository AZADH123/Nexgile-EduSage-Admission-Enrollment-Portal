variable "name" {
  type = string
}

variable "s3_bucket_arn" {
  type = string
}

variable "aws_region" {
  type    = string
  default = "us-east-1"
}

variable "github_repo" {
  type        = string
  description = "owner/repo for GitHub OIDC trust policy"
  default     = "AZADH123/Nexgile-EduSage-Admission-Enrollment-Portal"
}

variable "secrets_arn_pattern" {
  type    = string
  default = "arn:aws:secretsmanager:*:*:secret:nexgile-edusage/*"
}

variable "tags" {
  type    = map(string)
  default = {}
}

# Backend workload role (S3 private docs + AWS Bedrock + Secrets Manager — least privilege)
resource "aws_iam_policy" "backend_app" {
  name        = "${var.name}-backend-app-policy"
  description = "Least-privilege policy for Nexgile-EduSage FastAPI pods"

  policy = jsonencode({
    Version = "2012-10-17"
    Statement = [
      {
        Sid      = "S3StudentDocuments"
        Effect   = "Allow"
        Action   = ["s3:PutObject", "s3:GetObject", "s3:DeleteObject", "s3:ListBucket"]
        Resource = [var.s3_bucket_arn, "${var.s3_bucket_arn}/*"]
      },
      {
        Sid    = "BedrockRuntimeInvoke"
        Effect = "Allow"
        Action = ["bedrock:InvokeModel", "bedrock:InvokeModelWithResponseStream", "bedrock:Converse"]
        Resource = [
          "arn:aws:bedrock:${var.aws_region}::foundation-model/anthropic.claude-*",
          "arn:aws:bedrock:${var.aws_region}::foundation-model/amazon.titan-embed-*"
        ]
      },
      {
        Sid      = "SecretsManagerRead"
        Effect   = "Allow"
        Action   = ["secretsmanager:GetSecretValue", "secretsmanager:DescribeSecret"]
        Resource = [var.secrets_arn_pattern]
      }
    ]
  })

  tags = var.tags
}

# EKS Pod Identity role for backend service account
resource "aws_iam_role" "backend_pod_identity" {
  name = "${var.name}-backend-pod-role"
  assume_role_policy = jsonencode({
    Version = "2012-10-17"
    Statement = [
      {
        Effect    = "Allow"
        Principal = { Service = "pods.eks.amazonaws.com" }
        Action    = ["sts:AssumeRole", "sts:TagSession"]
      }
    ]
  })
  tags = var.tags
}

resource "aws_iam_role_policy_attachment" "backend_pod_attach" {
  role       = aws_iam_role.backend_pod_identity.name
  policy_arn = aws_iam_policy.backend_app.arn
}

# GitHub Actions OIDC provider & deploy role (zero static AWS keys in GitHub!)
resource "aws_iam_openid_connect_provider" "github" {
  url             = "https://token.actions.githubusercontent.com"
  client_id_list  = ["sts.amazonaws.com"]
  thumbprint_list = ["6938fd4d98bab03faadb97b34396831e3780aea1"]
  tags            = var.tags
}

resource "aws_iam_role" "github_actions" {
  name = "${var.name}-github-actions-role"
  assume_role_policy = jsonencode({
    Version = "2012-10-17"
    Statement = [
      {
        Effect    = "Allow"
        Principal = { Federated = aws_iam_openid_connect_provider.github.arn }
        Action    = "sts:AssumeRoleWithWebIdentity"
        Condition = {
          StringEquals = {
            "token.actions.githubusercontent.com:aud" = "sts.amazonaws.com"
          }
          StringLike = {
            "token.actions.githubusercontent.com:sub" = "repo:${var.github_repo}:*"
          }
        }
      }
    ]
  })
  tags = var.tags
}

output "backend_pod_role_arn" {
  value = aws_iam_role.backend_pod_identity.arn
}

output "github_actions_role_arn" {
  value = aws_iam_role.github_actions.arn
}
