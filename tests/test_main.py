import asyncio
import pytest

from app import main


@pytest.mark.asyncio
async def test_lifespan_starts_and_stops_monitoring(monkeypatch):
    started = False
    stopped = False

    async def mock_monitor_devices():
        nonlocal started, stopped

        started = True

        try:
            await asyncio.Event().wait()
        finally:
            stopped = True

    monkeypatch.setattr(
        main,
        "monitor_devices",
        mock_monitor_devices
    )

    async with main.lifespan(main.app):
        await asyncio.sleep(0)

        assert started is True
        assert stopped is False

    assert stopped is True


def test_prometheus_metrics_endpoint(client):
    response = client.get("/metrics")

    assert response.status_code == 200
    assert response.headers["content-type"].startswith("text/plain")
    assert "netpulse_cpu_usage_percent" in response.text