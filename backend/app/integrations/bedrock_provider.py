"""AWS Bedrock integration using IAM Roles / EKS Pod Identity (zero static keys).

Implements:
- Bedrock Runtime Converse API with retries, throttling handling, timeouts & tracing
- Bedrock Embedding generation (Titan Text Embeddings v2) for pgvector RAG
- Token usage accounting and Prometheus metric emission
- Safe PII-free logging (never logs student confidential info or credentials)
"""

import json
import logging
import time
import uuid
from typing import Any, Optional

from app.core.config import settings
from app.core.metrics import record_ai_metric

logger = logging.getLogger(__name__)


class BedrockClient:
    """Thin production wrapper around AWS Bedrock Runtime."""

    def __init__(self) -> None:
        self.region = settings.aws_region
        self.model_id = settings.bedrock_model_id
        self.embedding_model_id = settings.bedrock_embedding_model_id
        self._client = None

    @property
    def client(self):
        if self._client is None:
            import boto3  # type: ignore
            from botocore.config import Config  # type: ignore

            self._client = boto3.client(
                "bedrock-runtime",
                region_name=self.region,
                config=Config(
                    read_timeout=settings.bedrock_timeout_seconds,
                    connect_timeout=5,
                    retries={"max_attempts": settings.bedrock_max_retries, "mode": "adaptive"},
                ),
            )
        return self._client

    def converse(
        self,
        system_prompt: str,
        user_message: str,
        max_tokens: int = 512,
        temperature: float = 0.2,
    ) -> dict[str, Any]:
        """Call AWS Bedrock Converse API with tracing, throttling, and error metrics."""
        trace_id = uuid.uuid4().hex[:12]
        start = time.perf_counter()
        try:
            response = self.client.converse(
                modelId=self.model_id,
                system=[{"text": system_prompt}],
                messages=[{"role": "user", "content": [{"text": user_message}]}],
                inferenceConfig={"maxTokens": max_tokens, "temperature": temperature},
            )
            elapsed_ms = round((time.perf_counter() - start) * 1000, 1)
            output_blocks = response.get("output", {}).get("message", {}).get("content", [])
            text = "".join(block.get("text", "") for block in output_blocks).strip()
            usage = response.get("usage", {})
            record_ai_metric("bedrock", "success")
            logger.info(
                "bedrock.converse ok trace=%s model=%s latency_ms=%s in_tokens=%s out_tokens=%s",
                trace_id,
                self.model_id,
                elapsed_ms,
                usage.get("inputTokens"),
                usage.get("outputTokens"),
            )
            return {
                "text": text,
                "provider": "bedrock",
                "model_id": self.model_id,
                "trace_id": trace_id,
                "usage": usage,
                "latency_ms": elapsed_ms,
            }
        except Exception as exc:
            err_name = type(exc).__name__
            err_msg = str(exc)
            throttled = "Throttling" in err_name or "ThrottlingException" in err_msg
            record_ai_metric("bedrock", "throttled" if throttled else "error", throttled=throttled)
            logger.warning(
                "bedrock.converse failed trace=%s model=%s error=%s throttled=%s",
                trace_id,
                self.model_id,
                err_name,
                throttled,
            )
            raise

    def embed_text(self, text: str) -> list[float]:
        """Generate vector embedding via Bedrock Titan Text Embeddings v2."""
        payload = json.dumps(
            {"inputText": text[:8000], "dimensions": settings.pgvector_embedding_dim, "normalize": True}
        )
        try:
            resp = self.client.invoke_model(
                modelId=self.embedding_model_id,
                contentType="application/json",
                accept="application/json",
                body=payload,
            )
            body = json.loads(resp["body"].read())
            vector = body.get("embedding", [])
            record_ai_metric("bedrock-embed", "success")
            return vector
        except Exception as exc:
            err_name = type(exc).__name__
            throttled = "Throttling" in err_name or "ThrottlingException" in str(exc)
            record_ai_metric("bedrock-embed", "throttled" if throttled else "error", throttled=throttled)
            logger.warning("bedrock.embed failed model=%s error=%s", self.embedding_model_id, err_name)
            raise


_bedrock_singleton: Optional[BedrockClient] = None


def get_bedrock_client() -> BedrockClient:
    global _bedrock_singleton
    if _bedrock_singleton is None:
        _bedrock_singleton = BedrockClient()
    return _bedrock_singleton
