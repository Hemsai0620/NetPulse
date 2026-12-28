import asyncio
from datetime import datetime, timezone

from app.database import SessionLocal
from app.models.metric import Metric
from app.models.device_health import DeviceHealth
from app.services.snmp_service import poll_device
from app.monitoring.prometheus_metrics import update_prometheus_metrics
from app.monitoring.prometheus_metrics import update_device_status
from app.services.fault_detection import (
    evaluate_metrics,
    create_device_down_alert,
    resolve_device_down_alert
)
from app.monitoring.prometheus_metrics import update_alert_metrics

DEVICE_INFO = {
    1161: "Router-01",
    1162: "Switch-01",
    1163: "Server-01"
}

POLL_INTERVAL = 10


async def monitor_devices():
    print("NetPulse background monitoring started.")

    while True:
        for port, device_name in DEVICE_INFO.items():
            db = SessionLocal()

            try:
                # Try to collect metrics from the SNMP agent
                try:
                    data = await poll_device(port)

                except Exception as e:
                    # Mark the device as offline
                    health = db.query(DeviceHealth).filter(
                        DeviceHealth.port == port
                    ).first()

                    if not health:
                        health = DeviceHealth(
                            port=port,
                            device_name=device_name
                        )
                        db.add(health)

                    health.status = "offline"
                    create_device_down_alert(
                        db,
                        device_name,
                        port,
                        str(e)
                    )
                    update_device_status(device_name, port, False)
                    health.last_error = str(e)
                    
                    db.commit()
                    update_alert_metrics(db)

                    print(f"{device_name} is OFFLINE: {e}")
                    continue

                # Save collected metrics
                metric = Metric(
                    device_name=data["device_name"],
                    port=data["port"],
                    cpu_usage=data["cpu_usage"],
                    memory_usage=data["memory_usage"],
                    inbound_traffic=data["inbound_traffic"],
                    outbound_traffic=data["outbound_traffic"]
                )

                db.add(metric)

                # Update Prometheus metrics
                update_prometheus_metrics(data)

                # Evaluate alert thresholds
                evaluate_metrics(db, data)

                # Update device health
                health = db.query(DeviceHealth).filter(
                    DeviceHealth.port == port
                ).first()

                if not health:
                    health = DeviceHealth(
                        port=port,
                        device_name=data["device_name"]
                    )
                    db.add(health)

                health.device_name = data["device_name"]
                health.status = "online"
                resolve_device_down_alert(db, port)
                update_device_status(data["device_name"], port, True)
                health.last_seen = datetime.now(timezone.utc)
                health.last_error = None

        
                db.commit()
                update_alert_metrics(db)

                print(f"{device_name} is ONLINE")

            except Exception as e:
                db.rollback()
                print(f"Monitoring error for {device_name}: {e}")

            finally:
                db.close()

        print(f"Next polling cycle in {POLL_INTERVAL} seconds.")
        await asyncio.sleep(POLL_INTERVAL)