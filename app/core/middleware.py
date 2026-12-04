import logging
import re
import time
import uuid

from app.core.alerting import alert_manager
from app.core.metrics import request_metrics
from starlette.middleware.base import BaseHTTPMiddleware
from starlette.requests import Request
from starlette.responses import Response

logger = logging.getLogger(__name__)


class RequestIDMiddleware(BaseHTTPMiddleware):
    REQUEST_ID_PATTERN = re.compile(r"^[a-zA-Z0-9_-]{1,64}$")

    async def dispatch(
        self,
        request: Request,
        call_next,
    ) -> Response:
        start_time = time.perf_counter()
        request_id = request.headers.get("X-Request-ID")

        if (
            not request_id
            or not self.REQUEST_ID_PATTERN.fullmatch(request_id)
        ):
            request_id = str(uuid.uuid4())

        request.state.request_id = request_id

        try:
            response = await call_next(request)
        except Exception:
            duration_ms = (time.perf_counter() - start_time) * 1000
            if request.url.path != "/metrics":
                p95_latency_ms = request_metrics.record_request(
                    status_code=500,
                    duration_ms=duration_ms,
                )
                alert_manager.check_latency(p95_latency_ms)
                alert_manager.record_request(status_code=500)
            logger.exception(
                "Request failed",
                extra={
                    "request_id": request_id,
                    "method": request.method,
                    "path": request.url.path,
                    "duration_ms": round(duration_ms, 2),
                },
            )
            raise
        else:
            duration_ms = (time.perf_counter() - start_time) * 1000
            if request.url.path != "/metrics":
                p95_latency_ms = request_metrics.record_request(
                    status_code=response.status_code,
                    duration_ms=duration_ms,
                )
                alert_manager.check_latency(p95_latency_ms)
                alert_manager.record_request(status_code=response.status_code)
        logger.info(
            "Request completed",
            extra={
                "request_id": request_id,
                "method": request.method,
                "path": request.url.path,
                "status_code": response.status_code,
                "duration_ms": round(duration_ms, 2),
            },
        )

        response.headers["X-Request-ID"] = request_id

        return response
