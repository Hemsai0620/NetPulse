import asyncio

import pytest
from sqlalchemy.orm import sessionmaker

from app.models.metric import Metric
from app.models.device_health import DeviceHealth
from app.models.alert import Alert
from app.services import background_monitor as monitor


@pytest.fixture
def monitor_db(db_session, monkeypatch):
    TestingSession = sessionmaker(
        bind=db_session.get_bind(),
        autoflush=False,
        autocommit=False
    )

    monkeypatch.setattr(monitor, "SessionLocal", TestingSession)

    # Keep these tests independent of the real Prometheus registry.
    monkeypatch.setattr(
        monitor, "update_prometheus_metrics", lambda data: None
    )
    monkeypatch.setattr(
        monitor, "update_device_status", lambda *args: None
    )
    monkeypatch.setattr(
        monitor, "update_alert_metrics", lambda db: None
    )

    return db_session


async def stop_after_one_cycle(monkeypatch):
    async def stop_monitoring(delay):
        raise asyncio.CancelledError

    monkeypatch.setattr(monitor.asyncio, "sleep", stop_monitoring)


def sample_metrics(port, device_name):
    return {
        "device_name": device_name,
        "port": port,
        "cpu_usage": 40,
        "memory_usage": 50,
        "inbound_traffic": 100,
        "outbound_traffic": 200
    }


@pytest.mark.asyncio
async def test_monitor_devices_all_online(monitor_db, monkeypatch):
    async def mock_poll_device(port):
        return sample_metrics(port, monitor.DEVICE_INFO[port])

    monkeypatch.setattr(monitor, "poll_device", mock_poll_device)
    await stop_after_one_cycle(monkeypatch)

    with pytest.raises(asyncio.CancelledError):
        await monitor.monitor_devices()

    metrics = monitor_db.query(Metric).all()
    health_records = monitor_db.query(DeviceHealth).all()

    assert len(metrics) == 3
    assert len(health_records) == 3
    assert all(device.status == "online" for device in health_records)
    assert all(device.last_error is None for device in health_records)


@pytest.mark.asyncio
async def test_monitor_devices_creates_offline_alert(
    monitor_db, monkeypatch
):
    async def mock_poll_device(port):
        if port == 1162:
            raise RuntimeError("SNMP timeout")

        return sample_metrics(port, monitor.DEVICE_INFO[port])

    monkeypatch.setattr(monitor, "poll_device", mock_poll_device)
    await stop_after_one_cycle(monkeypatch)

    with pytest.raises(asyncio.CancelledError):
        await monitor.monitor_devices()

    health = (
        monitor_db.query(DeviceHealth)
        .filter(DeviceHealth.port == 1162)
        .first()
    )

    alert = (
        monitor_db.query(Alert)
        .filter(
            Alert.port == 1162,
            Alert.metric_name == "device_status"
        )
        .first()
    )

    assert health is not None
    assert health.status == "offline"
    assert health.last_error == "SNMP timeout"

    assert alert is not None
    assert alert.status == "active"
    assert alert.severity == "critical"

    # The other two devices should still have been monitored.
    assert monitor_db.query(Metric).count() == 2


@pytest.mark.asyncio
async def test_monitor_devices_resolves_alert_after_recovery(
    monitor_db, monkeypatch
):
    monitor_db.add(
        DeviceHealth(
            port=1162,
            device_name="Switch-01",
            status="offline",
            last_error="SNMP timeout"
        )
    )

    monitor_db.add(
        Alert(
            device_name="Switch-01",
            port=1162,
            metric_name="device_status",
            metric_value=0,
            threshold=1,
            severity="critical",
            message="Switch-01 is unreachable",
            status="active"
        )
    )
    monitor_db.commit()

    async def mock_poll_device(port):
        return sample_metrics(port, monitor.DEVICE_INFO[port])

    monkeypatch.setattr(monitor, "poll_device", mock_poll_device)
    await stop_after_one_cycle(monkeypatch)

    with pytest.raises(asyncio.CancelledError):
        await monitor.monitor_devices()

    health = monitor_db.query(DeviceHealth).filter_by(port=1162).first()
    alert = (
        monitor_db.query(Alert)
        .filter_by(port=1162, metric_name="device_status")
        .first()
    )

    assert health.status == "online"
    assert health.last_error is None
    assert health.last_seen is not None
    assert alert.status == "resolved"
    assert "recovered" in alert.message


@pytest.mark.asyncio
async def test_monitor_devices_handles_processing_error(
    monitor_db, monkeypatch
):
    async def mock_poll_device(port):
        return sample_metrics(port, monitor.DEVICE_INFO[port])

    def mock_evaluate_metrics(db, data):
        if data["port"] == 1161:
            raise RuntimeError("Test processing error")

    monkeypatch.setattr(monitor, "poll_device", mock_poll_device)
    monkeypatch.setattr(monitor, "evaluate_metrics", mock_evaluate_metrics)
    await stop_after_one_cycle(monkeypatch)

    with pytest.raises(asyncio.CancelledError):
        await monitor.monitor_devices()

    # The failed device's transaction should have been rolled back.
    assert (
        monitor_db.query(Metric)
        .filter_by(port=1161)
        .count()
        == 0
    )

    # The monitor should continue processing the other devices.
    assert (
        monitor_db.query(Metric)
        .filter_by(port=1162)
        .count()
        == 1
    )
    assert (
        monitor_db.query(Metric)
        .filter_by(port=1163)
        .count()
        == 1
    )