import sys

import can

from uds_isotp.consts import RX, TX
from uds_isotp.lib import sendIsotpPayload
from uds_isotp.lib_kernel import sendIsotpPayload as sendIsotpPayloadKernel


def main():
    payload = sys.argv[1].encode("ascii")  # eg. "WDB123456789012345"
    bus = can.Bus(interface="socketcan", channel="vcan0")
    # sendIsotpPayload(bus, payload, TX, RX)
    sendIsotpPayloadKernel(bus, payload, TX, RX)
    bus.shutdown()
