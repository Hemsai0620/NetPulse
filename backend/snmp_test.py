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


async def main():
    engine = SnmpEngine()

    target = await UdpTransportTarget.create(
        ("demo.pysnmp.com", 161),
        timeout=3,
        retries=1
    )

    error_indication, error_status, error_index, var_binds = await get_cmd(
        engine,
        CommunityData("public", mpModel=0),
        target,
        ContextData(),
        ObjectType(
            ObjectIdentity("1.3.6.1.2.1.1.1.0")
        )
    )

    if error_indication:
        print("Error:", error_indication)

    elif error_status:
        print("Error:", error_status.prettyPrint())

    else:
        for oid, value in var_binds:
            print(f"{oid} = {value}")

    engine.close_dispatcher()


asyncio.run(main())