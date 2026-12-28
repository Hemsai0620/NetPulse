
import pytest
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from app.database import Base
from app.models.alert import Alert
from app.services.fault_detection import (
    evaluate_metrics,
    create_device_down_alert,
    resolve_device_down_alert,
)


# Create an isolated in-memory SQLite database for testing
@pytest.fixture
def db():
    engine = create_engine(
        "sqlite://",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )

    Base.metadata.create_all(bind=engine)

    TestingSession = sessionmaker(
        autocommit=False,
        autoflush=False,
        bind=engine,
    )

    session = TestingSession()

    yield session

    session.close()
    Base.metadata.drop_all(bind=engine)
    engine.dispose()


def sample_data(cpu=50, memory=50):
    return {
        "device_name": "Router-01",
        "port": 1161,
        "cpu_usage": cpu,
        "memory_usage": memory,
        "inbound_traffic": 100.0,
        "outbound_traffic": 200.0,
    }


# 1. CPU threshold detection
def test_cpu_threshold_creates_critical_alert(db):
    evaluate_metrics(db, sample_data(cpu=85))
    db.commit()

    alert = db.query(Alert).filter(
        Alert.metric_name == "cpu_usage"
    ).first()

    assert alert is not None
    assert alert.metric_value == 85
    assert alert.threshold == 80
    assert alert.severity == "critical"
    assert alert.status == "active"


# 2. Memory threshold detection
def test_memory_threshold_creates_warning_alert(db):
    evaluate_metrics(db, sample_data(memory=90))
    db.commit()

    alert = db.query(Alert).filter(
        Alert.metric_name == "memory_usage"
    ).first()

    assert alert is not None
    assert alert.metric_value == 90
    assert alert.severity == "warning"
    assert alert.status == "active"


# 3. No alert when metrics are below threshold
def test_no_alert_when_metrics_are_normal(db):
    evaluate_metrics(db, sample_data(cpu=60, memory=70))
    db.commit()

    assert db.query(Alert).count() == 0


# 4. No duplicate active alerts for repeated violations
def test_duplicate_alert_prevention(db):
    evaluate_metrics(db, sample_data(cpu=85))
    db.commit()

    evaluate_metrics(db, sample_data(cpu=95))
    db.commit()

    alerts = db.query(Alert).filter(
        Alert.metric_name == "cpu_usage",
        Alert.status == "active",
    ).all()

    assert len(alerts) == 1
    assert alerts[0].metric_value == 95


# 5. Resolve metric alert when usage returns to normal
def test_metric_alert_resolves_after_recovery(db):
    evaluate_metrics(db, sample_data(cpu=90))
    db.commit()

    evaluate_metrics(db, sample_data(cpu=50))
    db.commit()

    alert = db.query(Alert).filter(
        Alert.metric_name == "cpu_usage"
    ).first()

    assert alert.status == "resolved"


# 6. Create device-down alert
def test_device_down_alert_creation(db):
    create_device_down_alert(
        db,
        "Router-01",
        1161,
        "Connection timeout",
    )
    db.commit()

    alert = db.query(Alert).filter(
        Alert.metric_name == "device_status"
    ).first()

    assert alert is not None
    assert alert.device_name == "Router-01"
    assert alert.port == 1161
    assert alert.metric_value == 0
    assert alert.severity == "critical"
    assert alert.status == "active"


# 7. Prevent duplicate device-down alerts
def test_duplicate_device_down_alert_prevention(db):
    create_device_down_alert(
        db, "Router-01", 1161, "Connection timeout"
    )
    db.commit()

    create_device_down_alert(
        db, "Router-01", 1161, "Connection refused"
    )
    db.commit()

    alerts = db.query(Alert).filter(
        Alert.metric_name == "device_status",
        Alert.status == "active",
    ).all()

    assert len(alerts) == 1
    assert "Connection refused" in alerts[0].message


# 8. Resolve device-down alert after recovery
def test_device_down_alert_resolves_after_recovery(db):
    create_device_down_alert(
        db, "Router-01", 1161, "Connection timeout"
    )
    db.commit()

    resolve_device_down_alert(db, 1161)
    db.commit()

    alert = db.query(Alert).filter(
        Alert.metric_name == "device_status"
    ).first()

    assert alert.status == "resolved"
    assert "recovered" in alert.message


# 9. Recovery should not affect other devices
def test_device_recovery_does_not_resolve_other_device_alert(db):
    create_device_down_alert(
        db, "Router-01", 1161, "Connection timeout"
    )

    create_device_down_alert(
        db, "Switch-01", 1162, "Connection timeout"
    )
    db.commit()

    resolve_device_down_alert(db, 1161)
    db.commit()

    router_alert = db.query(Alert).filter(
        Alert.port == 1161
    ).first()

    switch_alert = db.query(Alert).filter(
        Alert.port == 1162
    ).first()

    assert router_alert.status == "resolved"
    assert switch_alert.status == "active"
