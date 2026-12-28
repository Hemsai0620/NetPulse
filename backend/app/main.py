import asyncio
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.responses import Response
from prometheus_client import generate_latest, CONTENT_TYPE_LATEST

from app.database import Base, engine
from app.models import device, metric, alert, device_health
from app.routes import devices, monitoring, alerts
from app.services.background_monitor import monitor_devices


Base.metadata.create_all(bind=engine)


@asynccontextmanager
async def lifespan(app: FastAPI):
    # Start automatic monitoring when FastAPI starts
    monitor_task = asyncio.create_task(monitor_devices())

    yield

    # Stop monitoring cleanly when FastAPI shuts down
    monitor_task.cancel()

    try:
        await monitor_task
    except asyncio.CancelledError:
        print("NetPulse background monitoring stopped.")


app = FastAPI(
    title="NetPulse API",
    lifespan=lifespan
)

app.include_router(devices.router)
app.include_router(monitoring.router)
app.include_router(alerts.router)


@app.get("/")
def root():
    return {"message": "Welcome to NetPulse"}


@app.get("/health")
def health():
    return {"status": "healthy"}


@app.get("/metrics", include_in_schema=False)
def prometheus_metrics():
    return Response(
        content=generate_latest(),
        media_type=CONTENT_TYPE_LATEST
    )