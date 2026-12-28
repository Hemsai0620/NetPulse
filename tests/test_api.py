import pytest

from app.models.device import Device
from app.models.metric import Metric
from app.models.device_health import DeviceHealth
from app.models.alert import Alert


# -------------------------
# Root and health endpoints
# -------------------------

def test_root_endpoint(client):
    response = client.get("/")

    assert response.status_code == 200
    assert response.json() == {"message": "Welcome to NetPulse"}


def test_health_endpoint(client):
    response = client.get("/health")

    assert response.status_code == 200
    assert response.json() == {"status": "healthy"}


# -------------------------
# Device endpoints
# -------------------------

def test_create_device(client):
    payload = {
        "name": "Router-01",
        "ip_address": "192.168.1.1",
        "device_type": "router"
    }

    response = client.post("/devices/", json=payload)

    assert response.status_code == 200
    assert response.json()["name"] == "Router-01"
    assert response.json()["ip_address"] == "192.168.1.1"


def test_create_duplicate_device(client):
    payload = {
        "name": "Router-01",
        "ip_address": "192.168.1.1",
        "device_type": "router"
    }

    client.post("/devices/", json=payload)
    response = client.post("/devices/", json=payload)

    assert response.status_code == 409
    assert response.json()["detail"] == "Device already exists"


def test_get_devices(client):
    client.post("/devices/", json={
        "name": "Router-01",
        "ip_address": "192.168.1.1",
        "device_type": "router"
    })

    response = client.get("/devices/")

    assert response.status_code == 200
    assert len(response.json()) == 1


def test_get_device_by_id(client):
    create_response = client.post("/devices/", json={
        "name": "Router-01",
        "ip_address": "192.168.1.1",
        "device_type": "router"
    })

    device_id = create_response.json()["id"]

    response = client.get(f"/devices/{device_id}")

    assert response.status_code == 200
    assert response.json()["name"] == "Router-01"


def test_get_nonexistent_device(client):
    response = client.get("/devices/999")

    assert response.status_code == 404
    assert response.json()["detail"] == "Device not found"


# -------------------------
# Monitoring endpoints
# -------------------------

def test_get_metric_history(client, db_session):
    db_session.add(
        Metric(
            device_name="Router-01",
            port=1161,
            cpu_usage=45,
            memory_usage=60,
            inbound_traffic=100,
            outbound_traffic=200
        )
    )
    db_session.commit()

    response = client.get("/monitoring/history/1161")

    assert response.status_code == 200
    assert len(response.json()) == 1
    assert response.json()[0]["device_name"] == "Router-01"


def test_metric_history_invalid_port(client):
    response = client.get("/monitoring/history/9999")

    assert response.status_code == 404


@pytest.mark.parametrize("limit", [0, 101, -1])
def test_metric_history_invalid_limit(client, limit):
    response = client.get(
        f"/monitoring/history/1161?limit={limit}"
    )

    assert response.status_code == 400
    assert response.json()["detail"] == "Limit must be between 1 and 100"


def test_get_device_health(client, db_session):
    db_session.add(
        DeviceHealth(
            port=1161,
            device_name="Router-01",
            status="online",
            last_error=None
        )
    )
    db_session.commit()

    response = client.get("/monitoring/device-health")

    assert response.status_code == 200
    assert len(response.json()) == 1
    assert response.json()[0]["device_name"] == "Router-01"
    assert response.json()[0]["status"] == "online"


def test_poll_single_invalid_port(client):
    response = client.get("/monitoring/poll/9999")

    assert response.status_code == 404


def test_poll_single_device_success(client, monkeypatch):
    from app.routes import monitoring

    async def mock_poll_device(port):
        return {
            "device_name": "Router-01",
            "port": port,
            "cpu_usage": 40,
            "memory_usage": 50,
            "inbound_traffic": 100,
            "outbound_traffic": 200
        }

    monkeypatch.setattr(monitoring, "poll_device", mock_poll_device)
    monkeypatch.setattr(
        monitoring,
        "update_prometheus_metrics",
        lambda data: None
    )

    response = client.get("/monitoring/poll/1161")

    assert response.status_code == 200
    assert response.json()["device_name"] == "Router-01"


def test_poll_single_device_failure(client, monkeypatch):
    from app.routes import monitoring

    async def mock_poll_device(port):
        raise Exception("SNMP timeout")

    monkeypatch.setattr(monitoring, "poll_device", mock_poll_device)

    response = client.get("/monitoring/poll/1161")

    assert response.status_code == 503
    assert "SNMP monitoring failed" in response.json()["detail"]


def test_poll_all_devices(client, monkeypatch):
    from app.routes import monitoring

    async def mock_poll_device(port):
        return {
            "device_name": f"Device-{port}",
            "port": port,
            "cpu_usage": 40,
            "memory_usage": 50,
            "inbound_traffic": 100,
            "outbound_traffic": 200
        }

    monkeypatch.setattr(monitoring, "poll_device", mock_poll_device)
    monkeypatch.setattr(
        monitoring,
        "update_prometheus_metrics",
        lambda data: None
    )

    response = client.get("/monitoring/poll-all")

    assert response.status_code == 200
    assert response.json()["total_devices"] == 3
    assert len(response.json()["devices"]) == 3


def test_poll_all_with_offline_device(client, monkeypatch):
    from app.routes import monitoring

    async def mock_poll_device(port):
        if port == 1162:
            raise Exception("Device unreachable")

        return {
            "device_name": f"Device-{port}",
            "port": port,
            "cpu_usage": 40,
            "memory_usage": 50,
            "inbound_traffic": 100,
            "outbound_traffic": 200
        }

    monkeypatch.setattr(monitoring, "poll_device", mock_poll_device)
    monkeypatch.setattr(
        monitoring,
        "update_prometheus_metrics",
        lambda data: None
    )

    response = client.get("/monitoring/poll-all")

    assert response.status_code == 200
    assert response.json()["total_devices"] == 3

    devices = response.json()["devices"]

    offline_devices = [
        device for device in devices
        if device.get("status") == "offline"
    ]

    assert len(offline_devices) == 1
    assert offline_devices[0]["port"] == 1162


# -------------------------
# Alert endpoints
# -------------------------

def create_test_alert(db_session):
    alert = Alert(
        device_name="Router-01",
        port=1161,
        metric_name="cpu_usage",
        metric_value=90,
        threshold=80,
        severity="critical",
        message="CPU usage exceeded threshold"
    )

    db_session.add(alert)
    db_session.commit()
    db_session.refresh(alert)

    return alert


def test_get_active_alerts(client, db_session):
    create_test_alert(db_session)

    response = client.get("/alerts/")

    assert response.status_code == 200
    assert len(response.json()) == 1
    assert response.json()[0]["status"] == "active"


def test_get_all_alerts(client, db_session):
    alert = create_test_alert(db_session)
    alert.status = "resolved"
    db_session.commit()

    response = client.get("/alerts/?status=all")

    assert response.status_code == 200
    assert len(response.json()) == 1


def test_get_resolved_alerts(client, db_session):
    alert = create_test_alert(db_session)
    alert.status = "resolved"
    db_session.commit()

    response = client.get("/alerts/?status=resolved")

    assert response.status_code == 200
    assert len(response.json()) == 1


def test_get_alert_invalid_status(client):
    response = client.get("/alerts/?status=invalid")

    assert response.status_code == 400
    assert response.json()["detail"] == "Invalid status"


def test_get_alert_by_id(client, db_session):
    alert = create_test_alert(db_session)

    response = client.get(f"/alerts/{alert.id}")

    assert response.status_code == 200
    assert response.json()["id"] == alert.id


def test_get_nonexistent_alert(client):
    response = client.get("/alerts/999")

    assert response.status_code == 404


def test_acknowledge_alert(client, db_session):
    alert = create_test_alert(db_session)

    response = client.post(
        f"/alerts/{alert.id}/acknowledge"
    )

    assert response.status_code == 200
    assert response.json()["acknowledged"] is True


def test_acknowledge_nonexistent_alert(client):
    response = client.post("/alerts/999/acknowledge")

    assert response.status_code == 404

def test_poll_all_database_commit_failure(client, db_session, monkeypatch):
    from app.routes import monitoring

    async def mock_poll_device(port):
        return {
            "device_name": f"Device-{port}",
            "port": port,
            "cpu_usage": 40,
            "memory_usage": 50,
            "inbound_traffic": 100,
            "outbound_traffic": 200
        }

    def mock_commit_failure():
        raise RuntimeError("Database commit failed")

    monkeypatch.setattr(monitoring, "poll_device", mock_poll_device)
    monkeypatch.setattr(
        monitoring,
        "update_prometheus_metrics",
        lambda data: None
    )
    monkeypatch.setattr(
        db_session,
        "commit",
        mock_commit_failure
    )

    response = client.get("/monitoring/poll-all")

    assert response.status_code == 500
    assert response.json()["detail"] == "Failed to save collected metrics"