import sys

import can

from isotp.consts import RX, TX
from isotp.lib import sendIsotpPayload


def main():
    payload = bytes.fromhex(sys.argv[1])  # eg. "1003"
    bus = can.Bus(interface="socketcan", channel="vcan0")
    sendIsotpPayload(bus, payload, TX, RX)
    bus.shutdown()
