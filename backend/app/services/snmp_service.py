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
    "device_name": "1.3.6.1.3.9999.1.1.0",
    "cpu_usage": "1.3.6.1.3.9999.1.2.0",
    "memory_usage": "1.3.6.1.3.9999.1.3.0",
    "inbound_traffic": "1.3.6.1.3.9999.1.4.0",
    "outbound_traffic": "1.3.6.1.3.9999.1.5.0"
}

async def poll_device(port: int):
    snmp_engine = SnmpEngine()

    try:
        target = await UdpTransportTarget.create(
            ("127.0.0.1", port),
            timeout=2,
            retries=1
        )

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
            raise RuntimeError(str(error_indication))

        if error_status:
            raise RuntimeError(
                f"{error_status.prettyPrint()} at index "
                f"{error_index}"
            )

        values = {}

        for key, (oid, value) in zip(OIDS.keys(), var_binds):
            if key == "device_name":
                values[key] = value.prettyPrint()
            else:
                values[key] = int(value)

        values["port"] = port
        values["status"] = "online"

        return values

    finally:
        snmp_engine.close_dispatcher()