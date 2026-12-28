from sqlalchemy import Column, Integer, String, Float, DateTime, Boolean
from sqlalchemy.sql import func

from app.database import Base


class Alert(Base):
    __tablename__ = "alerts"

    id = Column(Integer, primary_key=True, index=True)

    device_name = Column(String, nullable=False, index=True)
    port = Column(Integer, nullable=False, index=True)

    metric_name = Column(String, nullable=False)
    metric_value = Column(Float, nullable=False)
    threshold = Column(Float, nullable=False)

    severity = Column(String, nullable=False)
    message = Column(String, nullable=False)

    status = Column(String, default="active", nullable=False)
    acknowledged = Column(Boolean, default=False, nullable=False)

    created_at = Column(
        DateTime(timezone=True),
        server_default=func.now()
    )