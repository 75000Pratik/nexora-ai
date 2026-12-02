
from app.core.metrics import RequestMetrics


def test_records_total_requests():
    metrics = RequestMetrics()

    metrics.record_request(200, 10.0)
    metrics.record_request(201, 20.0)

    result = metrics.get_metrics()

    assert result["total_requests"] == 2
    assert result["server_errors"] == 0


def test_counts_server_errors():
    metrics = RequestMetrics()

    metrics.record_request(200, 10.0)
    metrics.record_request(500, 20.0)
    metrics.record_request(503, 30.0)

    result = metrics.get_metrics()

    assert result["total_requests"] == 3
    assert result["server_errors"] == 2


def test_calculates_average_latency():
    metrics = RequestMetrics()

    metrics.record_request(200, 10.0)
    metrics.record_request(200, 20.0)
    metrics.record_request(200, 30.0)

    result = metrics.get_metrics()

    assert result["average_latency_ms"] == 20.0


def test_calculates_p95_latency():
    metrics = RequestMetrics()

    for duration in range(1, 101):
        metrics.record_request(200, float(duration))

    result = metrics.get_metrics()

    assert result["p95_latency_ms"] == 95.0


def test_limits_latency_sample_window():
    metrics = RequestMetrics(window_size=3)

    for duration in [10.0, 20.0, 30.0, 40.0]:
        metrics.record_request(200, duration)

    result = metrics.get_metrics()

    assert result["total_requests"] == 4
    assert result["latency_sample_size"] == 3
    assert result["average_latency_ms"] == 30.0


def test_empty_metrics():
    metrics = RequestMetrics()

    result = metrics.get_metrics()

    assert result == {
        "total_requests": 0,
        "server_errors": 0,
        "average_latency_ms": 0.0,
        "p95_latency_ms": 0.0,
        "latency_sample_size": 0,
    }
