from sqlalchemy.orm import Session

from app.models.alert import Alert


THRESHOLDS = {
    "cpu_usage": {
        "threshold": 80,
        "severity": "critical"
    },
    "memory_usage": {
        "threshold": 80,
        "severity": "warning"
    }
}


def evaluate_metrics(db: Session, data: dict):
    for metric_name, config in THRESHOLDS.items():

        value = data[metric_name]
        threshold = config["threshold"]

        active_alert = (
            db.query(Alert)
            .filter(
                Alert.port == data["port"],
                Alert.metric_name == metric_name,
                Alert.status == "active"
            )
            .first()
        )

        if value >= threshold:

            if active_alert:
                active_alert.metric_value = value
                active_alert.message = (
                    f"{metric_name} is {value}%, "
                    f"above threshold of {threshold}%"
                )

            else:
                alert = Alert(
                    device_name=data["device_name"],
                    port=data["port"],
                    metric_name=metric_name,
                    metric_value=value,
                    threshold=threshold,
                    severity=config["severity"],
                    message=(
                        f"{metric_name} is {value}%, "
                        f"above threshold of {threshold}%"
                    )
                )

                db.add(alert)

        elif active_alert:
            active_alert.status = "resolved"

def create_device_down_alert(db: Session, device_name: str, port: int, error: str):
    active_alert = (
        db.query(Alert)
        .filter(
            Alert.port == port,
            Alert.metric_name == "device_status",
            Alert.status == "active"
        )
        .first()
    )

    if active_alert:
        active_alert.message = (
            f"{device_name} is unreachable. Error: {error}"
        )
        return

    alert = Alert(
        device_name=device_name,
        port=port,
        metric_name="device_status",
        metric_value=0,
        threshold=1,
        severity="critical",
        message=f"{device_name} is unreachable. Error: {error}"
    )

    db.add(alert)


def resolve_device_down_alert(db: Session, port: int):
    active_alert = (
        db.query(Alert)
        .filter(
            Alert.port == port,
            Alert.metric_name == "device_status",
            Alert.status == "active"
        )
        .first()
    )

    if active_alert:
        active_alert.status = "resolved"
        active_alert.message = (
            f"{active_alert.device_name} has recovered and is online."
        )