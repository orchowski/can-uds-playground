import sys

import can

from uds_sim.consts import NEGATIVE_RESPONSE, RX, TX, Nrc
from uds_sim.lib_kernel import recv_isotp, send_isotp

SUBFUNCTION_SERVICES = (0x10, 0x3E)


def expects_no_response(req: bytes) -> bool:
    return len(req) >= 2 and req[0] in SUBFUNCTION_SERVICES and bool(req[1] & 0x80)


def describe_response(req: bytes, resp: bytes) -> str:
    if resp[0] == req[0] + 0x40:
        return "positive response"
    if resp[0] == NEGATIVE_RESPONSE and len(resp) >= 3 and resp[1] == req[0]:
        try:
            name = Nrc(resp[2]).name
        except ValueError:
            name = "unknown NRC"
        return f"negative response: NRC 0x{resp[2]:02X} ({name})"
    return "unexpected response"


def main():
    if len(sys.argv) != 2:
        raise SystemExit("usage: uv run uds_raw <hex request, e.g. 3E00>")

    req = bytes.fromhex(sys.argv[1])
    if not req:
        raise SystemExit("request cannot be empty")

    bus = can.Bus(interface="socketcan", channel="vcan0")
    try:
        print(f"request:  {req.hex(' ')}")
        send_isotp(bus, req, TX, RX)

        if expects_no_response(req):
            try:
                resp = recv_isotp(bus, RX, TX, timeout=0.5)
            except TimeoutError:
                print("response: <none> (suppressPosRsp OK)")
                return
            print(f"response: {resp.hex(' ')}")
            print("status:   unexpected response (suppressPosRsp bit set)")
            return

        resp = recv_isotp(bus, RX, TX)
        print(f"response: {resp.hex(' ')}")
        print(f"status:   {describe_response(req, resp)}")
    finally:
        bus.shutdown()


if __name__ == "__main__":
    main()
