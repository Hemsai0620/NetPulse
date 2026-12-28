from prometheus_client import Gauge
from app.models.alert import Alert

CPU_USAGE = Gauge(
    "netpulse_cpu_usage_percent",
    "CPU usage percentage",
    ["device_name", "port"]
)

MEMORY_USAGE = Gauge(
    "netpulse_memory_usage_percent",
    "Memory usage percentage",
    ["device_name", "port"]
)

INBOUND_TRAFFIC = Gauge(
    "netpulse_inbound_traffic",
    "Inbound network traffic",
    ["device_name", "port"]
)

OUTBOUND_TRAFFIC = Gauge(
    "netpulse_outbound_traffic",
    "Outbound network traffic",
    ["device_name", "port"]
)

DEVICE_STATUS = Gauge(
    "netpulse_device_status",
    "Device availability: 1 = online, 0 = offline",
    ["device_name", "port"]
)

ACTIVE_ALERTS = Gauge(
    "netpulse_active_alert",
    "Alert state: 1 = active, 0 = resolved",
    ["device_name", "port", "metric_name", "severity"]
)


def update_prometheus_metrics(data: dict):
    labels = {
        "device_name": data["device_name"],
        "port": str(data["port"])
    }

    CPU_USAGE.labels(**labels).set(data["cpu_usage"])
    MEMORY_USAGE.labels(**labels).set(data["memory_usage"])
    INBOUND_TRAFFIC.labels(**labels).set(data["inbound_traffic"])
    OUTBOUND_TRAFFIC.labels(**labels).set(data["outbound_traffic"])

def update_device_status(device_name: str, port: int, online: bool):
    DEVICE_STATUS.labels(
        device_name=device_name,
        port=str(port)
    ).set(1 if online else 0)

def update_alert_metrics(db):
    alerts = db.query(Alert).all()

    for alert in alerts:
        ACTIVE_ALERTS.labels(
            device_name=alert.device_name,
            port=str(alert.port),
            metric_name=alert.metric_name,
            severity=alert.severity
        ).set(1 if alert.status == "active" else 0)