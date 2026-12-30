terraform {
  required_version = ">= 1.10.0"

  required_providers {
    aws = {
      source  = "hashicorp/aws"
      version = "~> 5.75"
    }
  }

  backend "s3" {
    bucket       = "nexgile-edusage-tfstate-prod" # Replace with your bootstrap state bucket
    key          = "production/terraform.tfstate"
    region       = "us-east-1"
    encrypt      = true
    use_lockfile = true
  }
}

provider "aws" {
  region = var.aws_region
  default_tags {
    tags = local.common_tags
  }
}

variable "aws_region" {
  type    = string
  default = "us-east-1"
}

variable "environment" {
  type    = string
  default = "production"
}

variable "project" {
  type    = string
  default = "nexgile-edusage"
}

variable "documents_bucket_name" {
  type    = string
  default = "nexgile-edusage-documents-prod-CHANGE-ME"
}

locals {
  name         = "${var.project}-${var.environment}"
  cluster_name = "${local.name}-eks"
  common_tags = {
    Project     = "Nexgile-EduSage"
    Environment = var.environment
    ManagedBy   = "Terraform"
    Compliance  = "FERPA-Ready"
  }
}

module "vpc" {
  source               = "../../modules/vpc"
  name                 = local.name
  cluster_name         = local.cluster_name
  cidr_block           = "10.20.0.0/16"
  azs                  = ["${var.aws_region}a", "${var.aws_region}b", "${var.aws_region}c"]
  public_subnet_cidrs  = ["10.20.1.0/24", "10.20.2.0/24", "10.20.3.0/24"]
  private_subnet_cidrs = ["10.20.11.0/24", "10.20.12.0/24", "10.20.13.0/24"]
  db_subnet_cidrs      = ["10.20.21.0/24", "10.20.22.0/24", "10.20.23.0/24"]
  single_nat_gateway   = false # Multi-AZ NAT for production HA
  tags                 = local.common_tags
}

module "security" {
  source   = "../../modules/security"
  name     = local.name
  vpc_id   = module.vpc.vpc_id
  vpc_cidr = "10.20.0.0/16"
  tags     = local.common_tags
}

module "ecr" {
  source         = "../../modules/ecr"
  immutable_tags = true # Immutable production tags
  tags           = local.common_tags
}

module "s3" {
  source            = "../../modules/s3"
  bucket_name       = var.documents_bucket_name
  enable_versioning = true
  tags              = local.common_tags
}

module "rds" {
  source                  = "../../modules/rds"
  name                    = local.name
  instance_class          = "db.r6g.large"
  allocated_storage       = 100
  max_allocated_storage   = 500
  multi_az                = true
  deletion_protection     = true
  backup_retention_period = 30
  db_subnet_ids           = module.vpc.db_subnet_ids
  rds_security_group_id   = module.security.rds_sg_id
  tags                    = local.common_tags
}

module "eks" {
  source              = "../../modules/eks"
  cluster_name        = local.cluster_name
  private_subnet_ids  = module.vpc.private_subnet_ids
  node_instance_types = ["m6i.large"]
  desired_size        = 3
  min_size            = 3
  max_size            = 10
  tags                = local.common_tags
}

module "iam" {
  source        = "../../modules/iam"
  name          = local.name
  aws_region    = var.aws_region
  s3_bucket_arn = module.s3.bucket_arn
  tags          = local.common_tags
}

output "eks_cluster_name" { value = module.eks.cluster_name }
output "ecr_repository_urls" { value = module.ecr.repository_urls }
output "rds_endpoint" { value = module.rds.endpoint }
output "s3_bucket_name" { value = module.s3.bucket_name }
output "backend_pod_role_arn" { value = module.iam.backend_pod_role_arn }
output "github_actions_role_arn" { value = module.iam.github_actions_role_arn }
