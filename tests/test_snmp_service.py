import pytest

from types import SimpleNamespace
from app.services import snmp_service as snmp


class FakeValue:
    def __init__(self, value):
        self.value = value

    def prettyPrint(self):
        return str(self.value)

    def __int__(self):
        return int(self.value)


class FakeEngine:
    def __init__(self):
        self.closed = False

    def close_dispatcher(self):
        self.closed = True


@pytest.mark.asyncio
async def test_poll_device_success(monkeypatch):
    engine = FakeEngine()

    monkeypatch.setattr(snmp, "SnmpEngine", lambda: engine)

    async def mock_create(address, timeout, retries):
        return "mock-target"

    monkeypatch.setattr(
        snmp,
        "UdpTransportTarget",
        SimpleNamespace(create=mock_create)
    )

    async def mock_get_cmd(*args):
        values = [
            FakeValue("Router-01"),
            FakeValue(40),
            FakeValue(50),
            FakeValue(100),
            FakeValue(200)
        ]

        var_binds = [
            (f"oid-{i}", value)
            for i, value in enumerate(values)
        ]

        return None, 0, 0, var_binds

    monkeypatch.setattr(snmp, "get_cmd", mock_get_cmd)

    result = await snmp.poll_device(1161)

    assert result["device_name"] == "Router-01"
    assert result["cpu_usage"] == 40
    assert result["memory_usage"] == 50
    assert result["inbound_traffic"] == 100
    assert result["outbound_traffic"] == 200
    assert result["port"] == 1161
    assert result["status"] == "online"
    assert engine.closed is True


@pytest.mark.asyncio
async def test_poll_device_error_indication(monkeypatch):
    engine = FakeEngine()

    monkeypatch.setattr(snmp, "SnmpEngine", lambda: engine)

    async def mock_create(*args, **kwargs):
        return "mock-target"

    monkeypatch.setattr(
        snmp,
        "UdpTransportTarget",
        SimpleNamespace(create=mock_create)
    )

    async def mock_get_cmd(*args):
        return "Timeout", 0, 0, []

    monkeypatch.setattr(snmp, "get_cmd", mock_get_cmd)

    with pytest.raises(RuntimeError, match="Timeout"):
        await snmp.poll_device(1161)

    assert engine.closed is True


@pytest.mark.asyncio
async def test_poll_device_error_status(monkeypatch):
    engine = FakeEngine()

    monkeypatch.setattr(snmp, "SnmpEngine", lambda: engine)

    async def mock_create(*args, **kwargs):
        return "mock-target"

    monkeypatch.setattr(
        snmp,
        "UdpTransportTarget",
        SimpleNamespace(create=mock_create)
    )

    class FakeErrorStatus:
        def __bool__(self):
            return True

        def prettyPrint(self):
            return "noSuchName"

    async def mock_get_cmd(*args):
        return None, FakeErrorStatus(), 2, []

    monkeypatch.setattr(snmp, "get_cmd", mock_get_cmd)

    with pytest.raises(RuntimeError, match="noSuchName"):
        await snmp.poll_device(1161)

    assert engine.closed is True