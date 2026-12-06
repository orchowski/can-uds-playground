import sys

import can

from uds_sim.consts import RX, TX
from uds_sim.lib_kernel import recv_isotp, send_isotp


def main():
    if len(sys.argv) != 2:
        raise SystemExit("usage: uv run uds_raw <hex request, e.g. 3E00>")

    req = bytes.fromhex(sys.argv[1])
    bus = can.Bus(interface="socketcan", channel="vcan0")
    try:
        print(f"request:  {req.hex(' ')}")
        send_isotp(bus, req, TX, RX)
        resp = recv_isotp(bus, RX, TX)
        print(f"response: {resp.hex(' ')}")

        # TODO: walidacja odpowiedzi
        # pozytywna: resp[0] == req[0] + 0x40
        # negatywna: resp[0] == 0x7F and resp[1] == req[0] -> NRC = resp[2]
    finally:
        bus.shutdown()


if __name__ == "__main__":
    main()
