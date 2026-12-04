import logging
import threading
import time
from collections import deque


logger = logging.getLogger(__name__)


class AlertManager:
    def __init__(
        self,
        error_threshold: int = 5,
        error_window_seconds: int = 300,
        p95_latency_threshold_ms: float = 2000.0,
        min_latency_samples: int = 20,
    ):
        if error_threshold <= 0:
            raise ValueError("Error threshold must be greater than zero.")

        if error_window_seconds <= 0:
            raise ValueError("Error window must be greater than zero.")

        if p95_latency_threshold_ms <= 0:
            raise ValueError("Latency threshold must be greater than zero.")

        if min_latency_samples <= 0:
            raise ValueError("Minimum latency samples must be greater than zero.")

        self.error_threshold = error_threshold
        self.error_window_seconds = error_window_seconds
        self.p95_latency_threshold_ms = p95_latency_threshold_ms
        self.min_latency_samples = min_latency_samples

        self._lock = threading.Lock()
        self._server_errors = deque()
        self._latency_alert_active = False
        self._error_alert_active = False
        self._latency_samples = 0

    def record_request(
        self,
        status_code: int,
    ) -> None:
        now = time.monotonic()

        with self._lock:
            cutoff = now - self.error_window_seconds

            while (
                self._server_errors
                and self._server_errors[0] < cutoff
            ):
                self._server_errors.popleft()

            if status_code >= 500:
                self._server_errors.append(now)

            error_alert = (
                len(self._server_errors) >= self.error_threshold
            )

            if error_alert and not self._error_alert_active:
                logger.error(
                    "ALERT: HTTP 5xx error threshold exceeded",
                    extra={
                        "server_errors": len(self._server_errors),
                        "window_seconds": self.error_window_seconds,
                    },
                )

            self._error_alert_active = error_alert

    def check_latency(self, p95_latency_ms: float) -> None:
        with self._lock:
            self._latency_samples += 1
            latency_alert = (
                self._latency_samples >= self.min_latency_samples
                and p95_latency_ms > self.p95_latency_threshold_ms
            )

            if latency_alert and not self._latency_alert_active:
                logger.error(
                    "ALERT: P95 request latency threshold exceeded",
                    extra={
                        "p95_latency_ms": p95_latency_ms,
                        "threshold_ms": self.p95_latency_threshold_ms,
                    },
                )

            self._latency_alert_active = latency_alert


alert_manager = AlertManager()

