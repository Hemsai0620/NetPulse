from sqlalchemy import Column, Integer, String, DateTime
from sqlalchemy.sql import func

from app.database import Base


class DeviceHealth(Base):
    __tablename__ = "device_health"

    port = Column(Integer, primary_key=True, index=True)
    device_name = Column(String, nullable=False)
    status = Column(String, default="unknown", nullable=False)
    last_seen = Column(DateTime(timezone=True), nullable=True)
    last_error = Column(String, nullable=True)
    updated_at = Column(
        DateTime(timezone=True),
        server_default=func.now(),
        onupdate=func.now()
    )