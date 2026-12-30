"""AWS Secrets Manager helper for hydrating runtime secrets in Amazon EKS.

Never logs secret values. Uses the pod's IAM Role / EKS Pod Identity automatically.
"""

import json
import logging
import os

from app.core.config import settings

logger = logging.getLogger(__name__)


def hydrate_secrets_from_aws() -> int:
    """Fetch JSON secret payload from AWS Secrets Manager into process env when enabled."""
    if not settings.aws_secrets_manager_enabled or not settings.aws_secret_name:
        return 0
    try:
        import boto3  # type: ignore
        from botocore.exceptions import BotoCoreError, ClientError  # type: ignore

        client = boto3.client("secretsmanager", region_name=settings.aws_region)
        resp = client.get_secret_value(SecretId=settings.aws_secret_name)
        secret_str = resp.get("SecretString")
        if not secret_str:
            return 0
        payload = json.loads(secret_str)
        loaded = 0
        for key, value in payload.items():
            if key not in os.environ and value is not None:
                os.environ[key] = str(value)
                loaded += 1
        logger.info("Hydrated %d configuration key(s) from AWS Secrets Manager.", loaded)
        return loaded
    except (ImportError, BotoCoreError, ClientError, ValueError) as exc:
        logger.error("Failed to load secrets from AWS Secrets Manager (%s): %s", settings.aws_secret_name, type(exc).__name__)
        return 0
