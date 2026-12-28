from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from pydantic import BaseModel
from app.database import get_db
from app.models.device import Device

router = APIRouter(prefix="/devices", tags=["Devices"])


class DeviceCreate(BaseModel):
    name: str
    ip_address: str
    device_type: str


@router.post("/")
def create_device(device: DeviceCreate, db: Session = Depends(get_db)):
    existing = db.query(Device).filter(
        Device.ip_address == device.ip_address
    ).first()

    if existing:
        raise HTTPException(status_code=409, detail="Device already exists")

    new_device = Device(**device.model_dump())

    db.add(new_device)
    db.commit()
    db.refresh(new_device)

    return new_device


@router.get("/")
def get_devices(db: Session = Depends(get_db)):
    return db.query(Device).all()


@router.get("/{device_id}")
def get_device(device_id: int, db: Session = Depends(get_db)):
    device = db.query(Device).filter(Device.id == device_id).first()

    if not device:
        raise HTTPException(status_code=404, detail="Device not found")

    return device