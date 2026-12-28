
import asyncio

from pysnmp.hlapi.v3arch.asyncio import (
    SnmpEngine,
    CommunityData,
    UdpTransportTarget,
    ContextData,
    ObjectType,
    ObjectIdentity,
    get_cmd
)


OIDS = {
    "Device Name": "1.3.6.1.3.9999.1.1.0",
    "CPU Usage": "1.3.6.1.3.9999.1.2.0",
    "Memory Usage": "1.3.6.1.3.9999.1.3.0",
    "Inbound Traffic": "1.3.6.1.3.9999.1.4.0",
    "Outbound Traffic": "1.3.6.1.3.9999.1.5.0"
}


async def monitor_device(port):

    snmp_engine = SnmpEngine()

    target = await UdpTransportTarget.create(
        ("127.0.0.1", port),
        timeout=2,
        retries=1
    )

    print(f"\nMonitoring device at port {port}")

    error_indication, error_status, error_index, var_binds = await get_cmd(
        snmp_engine,
        CommunityData("netpulse-demo", mpModel=1),
        target,
        ContextData(),
        *[
            ObjectType(ObjectIdentity(oid))
            for oid in OIDS.values()
        ]
    )

    if error_indication:
        print("Connection error:", error_indication)

    elif error_status:
        print("SNMP error:", error_status.prettyPrint())

    else:
        for (label, _), (oid, value) in zip(OIDS.items(), var_binds):
            print(f"{label}: {value.prettyPrint()}")

    snmp_engine.close_dispatcher()


async def main():

    ports = [1161, 1162, 1163]

    for port in ports:
        await monitor_device(port)


asyncio.run(main())
