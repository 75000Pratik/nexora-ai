import math
import threading
from collections import deque


class RequestMetrics:
    def __init__(self, window_size: int = 1000):
        self._lock = threading.Lock()
        self._total_requests = 0
        self._server_errors = 0
        self._durations = deque(maxlen=window_size)

    def record_request(
        self,
        status_code: int,
        duration_ms: float,
    ) -> float:
        with self._lock:
            self._total_requests += 1

            if status_code >= 500:
                self._server_errors += 1

            self._durations.append(duration_ms)

            durations = sorted(self._durations)

            p95_ms = (
                durations[math.ceil(0.95 * len(durations)) - 1]
                if durations else 0.0
            )

            return round(p95_ms, 2)

    def get_metrics(self) -> dict:
        with self._lock:
            durations = sorted(self._durations)

            average_ms = (
                sum(durations) / len(durations)
                if durations else 0.0
            )

            p95_ms = (
                durations[math.ceil(0.95 * len(durations)) - 1]
                if durations else 0.0
            )

            return {
                "total_requests": self._total_requests,
                "server_errors": self._server_errors,
                "average_latency_ms": round(average_ms, 2),
                "p95_latency_ms": round(p95_ms, 2),
                "latency_sample_size": len(durations),
            }


request_metrics = RequestMetrics()
