
import argparse
import random

from pysnmp.entity import engine, config
from pysnmp.entity.rfc3413 import cmdrsp, context
from pysnmp.carrier.asyncio.dgram import udp
from pysnmp.proto.api import v2c


parser = argparse.ArgumentParser()

parser.add_argument("--name", required=True)
parser.add_argument("--port", type=int, required=True)
parser.add_argument("--cpu", type=int, default=40)
parser.add_argument("--memory", type=int, default=60)
parser.add_argument("--inbound", type=int, default=1200)
parser.add_argument("--outbound", type=int, default=800)

args = parser.parse_args()

snmp_engine = engine.SnmpEngine()

config.add_transport(
    snmp_engine,
    udp.DOMAIN_NAME,
    udp.UdpTransport().open_server_mode(("127.0.0.1", args.port))
)

config.add_v1_system(
    snmp_engine,
    "netpulse-area",
    "netpulse-demo"
)

config.add_vacm_user(
    snmp_engine,
    2,
    "netpulse-area",
    "noAuthNoPriv",
    (1, 3, 6, 1, 3, 9999)
)

snmp_context = context.SnmpContext(snmp_engine)

mib_builder = snmp_context.get_mib_instrum().get_mib_builder()

MibScalar, MibScalarInstance = mib_builder.import_symbols(
    "SNMPv2-SMI",
    "MibScalar",
    "MibScalarInstance"
)


class DynamicMibInstance(MibScalarInstance):
    def __init__(self, name, instance_id, syntax, initial_value, provider):
        super().__init__(name, instance_id, syntax.clone(initial_value))
        self.provider = provider

    def getValue(self, name, **context):
        return self.getSyntax().clone(self.provider())


base_oid = (1, 3, 6, 1, 3, 9999, 1)

metrics = [
    ("deviceName", 1, v2c.OctetString(), "", lambda: args.name),
    ("cpuUsage", 2, v2c.Integer32(), 0,
     lambda: random.randint(max(0, args.cpu - 10), min(100, args.cpu + 10))),
    ("memoryUsage", 3, v2c.Integer32(), 0,
     lambda: random.randint(max(0, args.memory - 5), min(100, args.memory + 5))),
    ("inboundTraffic", 4, v2c.Integer32(), 0, lambda: args.inbound),
    ("outboundTraffic", 5, v2c.Integer32(), 0, lambda: args.outbound)
]

mib_objects = []

for name, index, syntax, initial_value, provider in metrics:
    oid = base_oid + (index,)

    mib_objects.append(MibScalar(oid, syntax))

    mib_objects.append(
        DynamicMibInstance(
            oid, (0,), syntax, initial_value, provider
        )
    )

mib_builder.export_symbols("__NETPULSE_MIB", *mib_objects)
cmdrsp.GetCommandResponder(snmp_engine, snmp_context)
cmdrsp.NextCommandResponder(snmp_engine, snmp_context)
cmdrsp.BulkCommandResponder(snmp_engine, snmp_context)

snmp_engine.transport_dispatcher.job_started(1)

print(f"SNMP Agent started: {args.name}")
print(f"Listening at 127.0.0.1:{args.port}")

try:
    snmp_engine.open_dispatcher()
except KeyboardInterrupt:
    print("Stopping SNMP Agent...")
finally:
    snmp_engine.close_dispatcher()
