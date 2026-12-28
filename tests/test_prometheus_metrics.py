from app.monitoring import prometheus_metrics as metrics
from app.models.alert import Alert


def test_update_prometheus_metrics():
    data = {
        "device_name": "Test-Router",
        "port": 1191,
        "cpu_usage": 45,
        "memory_usage": 60,
        "inbound_traffic": 120,
        "outbound_traffic": 220
    }

    metrics.update_prometheus_metrics(data)

    labels = {
        "device_name": "Test-Router",
        "port": "1191"
    }

    assert metrics.CPU_USAGE.labels(**labels)._value.get() == 45
    assert metrics.MEMORY_USAGE.labels(**labels)._value.get() == 60
    assert metrics.INBOUND_TRAFFIC.labels(**labels)._value.get() == 120
    assert metrics.OUTBOUND_TRAFFIC.labels(**labels)._value.get() == 220


def test_update_device_status():
    metrics.update_device_status("Test-Router", 1192, True)

    assert metrics.DEVICE_STATUS.labels(
        device_name="Test-Router",
        port="1192"
    )._value.get() == 1

    metrics.update_device_status("Test-Router", 1192, False)

    assert metrics.DEVICE_STATUS.labels(
        device_name="Test-Router",
        port="1192"
    )._value.get() == 0


def test_update_alert_metrics(db_session):
    db_session.add_all([
        Alert(
            device_name="Test-Router",
            port=1193,
            metric_name="cpu_usage",
            metric_value=90,
            threshold=80,
            severity="critical",
            message="CPU threshold exceeded",
            status="active"
        ),
        Alert(
            device_name="Test-Switch",
            port=1194,
            metric_name="memory_usage",
            metric_value=90,
            threshold=80,
            severity="warning",
            message="Memory threshold exceeded",
            status="resolved"
        )
    ])
    db_session.commit()

    metrics.update_alert_metrics(db_session)

    assert metrics.ACTIVE_ALERTS.labels(
        device_name="Test-Router",
        port="1193",
        metric_name="cpu_usage",
        severity="critical"
    )._value.get() == 1

    assert metrics.ACTIVE_ALERTS.labels(
        device_name="Test-Switch",
        port="1194",
        metric_name="memory_usage",
        severity="warning"
    )._value.get() == 0