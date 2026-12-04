
import logging

from app.core.alerting import AlertManager


def test_alerts_when_server_error_threshold_is_reached(caplog):
    manager = AlertManager(error_threshold=3)

    with caplog.at_level(logging.ERROR, logger="app.core.alerting"):
        manager.record_request(500)
        manager.record_request(503)

        assert not any(
            "HTTP 5xx error threshold exceeded" in record.message
            for record in caplog.records
        )

        manager.record_request(500)

    alerts = [
        record
        for record in caplog.records
        if "HTTP 5xx error threshold exceeded" in record.message
    ]

    assert len(alerts) == 1
    assert alerts[0].levelname == "ERROR"


def test_does_not_repeat_active_server_error_alert(caplog):
    manager = AlertManager(error_threshold=2)

    with caplog.at_level(logging.ERROR, logger="app.core.alerting"):
        manager.record_request(500)
        manager.record_request(500)
        manager.record_request(503)

    alerts = [
        record
        for record in caplog.records
        if "HTTP 5xx error threshold exceeded" in record.message
    ]

    assert len(alerts) == 1


def test_alerts_when_p95_latency_exceeds_threshold(caplog):
    manager = AlertManager(p95_latency_threshold_ms=2000.0, min_latency_samples=1)

    with caplog.at_level(logging.ERROR, logger="app.core.alerting"):
        manager.check_latency(2500.0)

    alerts = [
        record
        for record in caplog.records
        if "P95 request latency threshold exceeded" in record.message
    ]

    assert len(alerts) == 1
    assert alerts[0].levelname == "ERROR"


def test_does_not_alert_when_latency_is_normal(caplog):
    manager = AlertManager(p95_latency_threshold_ms=2000.0, min_latency_samples=1)

    with caplog.at_level(logging.ERROR, logger="app.core.alerting"):
        manager.check_latency(1500.0)

    assert not caplog.records


def test_does_not_repeat_active_latency_alert(caplog):
    manager = AlertManager(p95_latency_threshold_ms=2000.0, min_latency_samples=1)

    with caplog.at_level(logging.ERROR, logger="app.core.alerting"):
        manager.check_latency(2500.0)
        manager.check_latency(3000.0)

    alerts = [
        record
        for record in caplog.records
        if "P95 request latency threshold exceeded" in record.message
    ]

    assert len(alerts) == 1



def test_latency_alert_waits_for_minimum_samples(caplog):
    manager = AlertManager(
        p95_latency_threshold_ms=2000.0,
        min_latency_samples=3,
    )

    with caplog.at_level(logging.ERROR, logger="app.core.alerting"):
        manager.check_latency(2500.0)
        manager.check_latency(2600.0)

        assert not any(
            "P95 request latency threshold exceeded" in record.message
            for record in caplog.records
        )

        manager.check_latency(2700.0)

    alerts = [
        record
        for record in caplog.records
        if "P95 request latency threshold exceeded" in record.message
    ]

    assert len(alerts) == 1


def test_server_error_alert_recovers_after_window_expires(monkeypatch, caplog):
    manager = AlertManager(
        error_threshold=2,
        error_window_seconds=10,
    )

    current_time = [100.0]
    monkeypatch.setattr("app.core.alerting.time.monotonic", lambda: current_time[0])

    with caplog.at_level(logging.ERROR, logger="app.core.alerting"):
        manager.record_request(500)
        manager.record_request(503)

        current_time[0] = 111.0
        manager.record_request(200)

        current_time[0] = 112.0
        manager.record_request(500)
        manager.record_request(503)

    alerts = [
        record
        for record in caplog.records
        if "HTTP 5xx error threshold exceeded" in record.message
    ]

    assert len(alerts) == 2
