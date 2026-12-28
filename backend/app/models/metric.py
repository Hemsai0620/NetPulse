from sqlalchemy import Column, Integer, String, Float, DateTime
from sqlalchemy.sql import func

from app.database import Base


class Metric(Base):
    __tablename__ = "metrics"

    id = Column(Integer, primary_key=True, index=True)

    device_name = Column(String, nullable=False, index=True)
    port = Column(Integer, nullable=False, index=True)

    cpu_usage = Column(Float, nullable=False)
    memory_usage = Column(Float, nullable=False)

    inbound_traffic = Column(Float, nullable=False)
    outbound_traffic = Column(Float, nullable=False)

    collected_at = Column(
        DateTime(timezone=True),
        server_default=func.now(),
        index=True
    )