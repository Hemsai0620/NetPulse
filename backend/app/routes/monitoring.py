from fastapi import APIRouter, HTTPException, Depends
from sqlalchemy.orm import Session
from app.services.fault_detection import evaluate_metrics

from app.database import get_db
from app.models.metric import Metric
from app.services.snmp_service import poll_device

from app.monitoring.prometheus_metrics import update_prometheus_metrics

from app.models.device_health import DeviceHealth

router = APIRouter(prefix="/monitoring", tags=["Monitoring"])

DEVICE_PORTS = [1161, 1162, 1163]


def save_metric(db: Session, data: dict):
    metric = Metric(
        device_name=data["device_name"],
        port=data["port"],
        cpu_usage=data["cpu_usage"],
        memory_usage=data["memory_usage"],
        inbound_traffic=data["inbound_traffic"],
        outbound_traffic=data["outbound_traffic"]
    )

    db.add(metric)

    update_prometheus_metrics(data)
    evaluate_metrics(db,data)
    
    return metric


@router.get("/poll/{port}")
async def poll_single_device(
    port: int,
    db: Session = Depends(get_db)
):
    if port not in DEVICE_PORTS:
        raise HTTPException(
            status_code=404,
            detail="Unknown simulated device port"
        )

    try:
        data = await poll_device(port)
        save_metric(db, data)
        db.commit()
        return data

    except Exception as e:
        db.rollback()
        raise HTTPException(
            status_code=503,
            detail=f"SNMP monitoring failed: {str(e)}"
        )


@router.get("/poll-all")
async def poll_all_devices(
    db: Session = Depends(get_db)
):
    results = []

    try:
        for port in DEVICE_PORTS:
            try:
                data = await poll_device(port)
                save_metric(db, data)
                results.append(data)

            except Exception as e:
                results.append({
                    "port": port,
                    "status": "offline",
                    "error": str(e)
                })

        db.commit()

    except Exception:
        db.rollback()
        raise HTTPException(
            status_code=500,
            detail="Failed to save collected metrics"
        )

    return {
        "total_devices": len(results),
        "devices": results
    }


@router.get("/history/{port}")
def get_metric_history(
    port: int,
    limit: int = 20,
    db: Session = Depends(get_db)
):
    if port not in DEVICE_PORTS:
        raise HTTPException(
            status_code=404,
            detail="Unknown simulated device port"
        )

    if limit < 1 or limit > 100:
        raise HTTPException(
            status_code=400,
            detail="Limit must be between 1 and 100"
        )

    metrics = (
        db.query(Metric)
        .filter(Metric.port == port)
        .order_by(Metric.collected_at.desc())
        .limit(limit)
        .all()
    )

    return metrics

@router.get("/device-health")
def get_device_health(db: Session = Depends(get_db)):
    devices = (
        db.query(DeviceHealth)
        .order_by(DeviceHealth.port)
        .all()
    )

    return [
        {
            "device_name": device.device_name,
            "port": device.port,
            "status": device.status,
            "last_seen": device.last_seen,
            "last_error": device.last_error
        }
        for device in devices
    ]