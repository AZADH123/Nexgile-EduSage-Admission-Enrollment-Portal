"""Lightweight Prometheus metrics registry and ASGI request instrumentation.

Avoids mandatory heavy dependencies while exposing standard Prometheus text format
at `/metrics` for scraping by Prometheus + Grafana dashboards on Amazon EKS.
"""

from collections import defaultdict
import threading
import time

from fastapi import Request, Response
from starlette.middleware.base import BaseHTTPMiddleware

_LOCK = threading.Lock()
_REQUEST_COUNT: dict[tuple[str, str, int], int] = defaultdict(int)
_REQUEST_LATENCY_SUM: dict[tuple[str, str], float] = defaultdict(float)
_REQUEST_LATENCY_COUNT: dict[tuple[str, str], int] = defaultdict(int)
_AI_REQUEST_COUNT: dict[tuple[str, str], int] = defaultdict(int)
_AI_THROTTLE_COUNT: int = 0
_APP_START_TIME = time.time()


def record_ai_metric(provider: str, status: str, throttled: bool = False) -> None:
    """Increment AI/Bedrock invocation and throttling counters."""
    global _AI_THROTTLE_COUNT
    with _LOCK:
        _AI_REQUEST_COUNT[(provider, status)] += 1
        if throttled:
            _AI_THROTTLE_COUNT += 1


class PrometheusMetricsMiddleware(BaseHTTPMiddleware):
    """Collect per-route HTTP request count and duration metrics."""

    async def dispatch(self, request: Request, call_next) -> Response:
        start = time.perf_counter()
        response = await call_next(request)
        elapsed = time.perf_counter() - start
        path = request.url.path
        if path != "/metrics":
            # Normalize numeric IDs to prevent cardinality explosion
            parts = ["{id}" if p.isdigit() else p for p in path.split("/")]
            norm_path = "/".join(parts)
            method = request.method
            status_code = response.status_code
            with _LOCK:
                _REQUEST_COUNT[(method, norm_path, status_code)] += 1
                _REQUEST_LATENCY_SUM[(method, norm_path)] += elapsed
                _REQUEST_LATENCY_COUNT[(method, norm_path)] += 1
        return response


def render_prometheus_metrics() -> str:
    """Render metrics in Prometheus exposition text format 0.0.4."""
    lines: list[str] = [
        "# HELP edusage_uptime_seconds Application uptime in seconds.",
        "# TYPE edusage_uptime_seconds gauge",
        f"edusage_uptime_seconds {time.time() - _APP_START_TIME:.2f}",
        "# HELP edusage_http_requests_total Total HTTP requests.",
        "# TYPE edusage_http_requests_total counter",
    ]
    with _LOCK:
        for (method, path, code), count in sorted(_REQUEST_COUNT.items()):
            lines.append(
                f'edusage_http_requests_total{{method="{method}",path="{path}",status="{code}"}} {count}'
            )
        lines.extend(
            [
                "# HELP edusage_http_request_duration_seconds_sum Cumulative HTTP request duration.",
                "# TYPE edusage_http_request_duration_seconds_sum counter",
            ]
        )
        for (method, path), total_s in sorted(_REQUEST_LATENCY_SUM.items()):
            lines.append(
                f'edusage_http_request_duration_seconds_sum{{method="{method}",path="{path}"}} {total_s:.6f}'
            )
        lines.extend(
            [
                "# HELP edusage_http_request_duration_seconds_count Count of timed HTTP requests.",
                "# TYPE edusage_http_request_duration_seconds_count counter",
            ]
        )
        for (method, path), cnt in sorted(_REQUEST_LATENCY_COUNT.items()):
            lines.append(
                f'edusage_http_request_duration_seconds_count{{method="{method}",path="{path}"}} {cnt}'
            )
        lines.extend(
            [
                "# HELP edusage_ai_requests_total Total AI/Bedrock requests by provider and status.",
                "# TYPE edusage_ai_requests_total counter",
            ]
        )
        for (provider, status), cnt in sorted(_AI_REQUEST_COUNT.items()):
            lines.append(
                f'edusage_ai_requests_total{{provider="{provider}",status="{status}"}} {cnt}'
            )
        lines.extend(
            [
                "# HELP edusage_ai_throttled_total Total AI/Bedrock throttled requests.",
                "# TYPE edusage_ai_throttled_total counter",
                f"edusage_ai_throttled_total {_AI_THROTTLE_COUNT}",
            ]
        )
    return "\n".join(lines) + "\n"
