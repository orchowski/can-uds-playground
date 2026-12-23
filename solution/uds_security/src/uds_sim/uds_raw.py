import os
import sys
import time

import can

from uds_sim.consts import NEGATIVE_RESPONSE, RX, TX, Nrc
from uds_sim.lib_kernel import recv_isotp, send_isotp
from uds_sim.lib_uds import security_key

SUBFUNCTION_SERVICES = (0x10, 0x3E)
REQUEST_DELAY_S = 0.5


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


def parse_scenario(path: str) -> list[tuple[str, object]]:
    steps: list[tuple[str, object]] = []
    with open(path) as f:
        for lineno, raw in enumerate(f, 1):
            line = raw.split("#", 1)[0].strip()
            if not line:
                continue
            parts = line.split()
            if parts[0] in ("sleep", "wait"):
                if len(parts) != 2:
                    raise SystemExit(f"{path}:{lineno}: usage: sleep <seconds>")
                steps.append(("sleep", float(parts[1])))
                continue
            if parts[0] == "unlock":
                if len(parts) != 1:
                    raise SystemExit(f"{path}:{lineno}: usage: unlock")
                steps.append(("unlock", None))
                continue
            try:
                req = bytes.fromhex(line)
            except ValueError:
                raise SystemExit(f"{path}:{lineno}: invalid hex: {line!r}")
            if not req:
                raise SystemExit(f"{path}:{lineno}: request cannot be empty")
            steps.append(("request", req))
    return steps


def build_steps(args: list[str]) -> list[tuple[str, object]]:
    if len(args) == 1 and os.path.isfile(args[0]):
        return parse_scenario(args[0])
    steps: list[tuple[str, object]] = []
    for arg in args:
        try:
            req = bytes.fromhex(arg)
        except ValueError:
            raise SystemExit(f"invalid hex request: {arg!r}")
        if not req:
            raise SystemExit("request cannot be empty")
        steps.append(("request", req))
    return steps


def run_request(bus: can.BusABC, req: bytes) -> bytes | None:
    try:
        return _run_request(bus, req)
    finally:
        time.sleep(REQUEST_DELAY_S)


def _run_request(bus: can.BusABC, req: bytes) -> bytes | None:
    print(f"request:  {req.hex(' ')}")
    send_isotp(bus, req, TX, RX)

    if expects_no_response(req):
        try:
            resp = recv_isotp(bus, RX, TX, timeout=0.5)
        except TimeoutError:
            print("response: <none> (suppressPosRsp OK)")
            return None
        print(f"response: {resp.hex(' ')}")
        print("status:   unexpected response (suppressPosRsp bit set)")
        return resp

    try:
        resp = recv_isotp(bus, RX, TX)
    except TimeoutError:
        print("response: <timeout>")
        return None
    print(f"response: {resp.hex(' ')}")
    print(f"status:   {describe_response(req, resp)}")
    return resp


def unlock(bus: can.BusABC):
    resp = run_request(bus, bytes([0x27, 0x01]))
    if resp is None or len(resp) < 10 or resp[:2] != bytes([0x67, 0x01]):
        raise SystemExit("unlock: failed to get seed")
    seed = resp[2:10]
    run_request(bus, bytes([0x27, 0x02]) + security_key(seed))


def main():
    if len(sys.argv) < 2:
        raise SystemExit("usage: uv run uds_raw <hex request... | scenario file>")

    steps = build_steps(sys.argv[1:])
    bus = can.Bus(interface="socketcan", channel="vcan0")
    try:
        for kind, value in steps:
            if kind == "sleep":
                time.sleep(value)
            elif kind == "unlock":
                unlock(bus)
            else:
                run_request(bus, value)
    finally:
        bus.shutdown()


if __name__ == "__main__":
    main()
