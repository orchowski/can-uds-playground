import os
import sys
import time

import can

from uds_sim.consts import DIDS, NEGATIVE_RESPONSE, RX, TX, Nrc
from uds_sim.lib_kernel import recv_isotp, send_isotp

SUBFUNCTION_SERVICES = (0x10, 0x3E)


def expects_no_response(req: bytes) -> bool:
    return len(req) >= 2 and req[0] in SUBFUNCTION_SERVICES and bool(req[1] & 0x80)


def request_dids(req: bytes) -> list[int]:
    if req[0] == 0x22:
        return [int.from_bytes(req[i:i + 2], "big") for i in range(1, len(req) - 1, 2)]
    if req[0] == 0x2E and len(req) >= 3:
        return [int.from_bytes(req[1:3], "big")]
    return []


def describe_request(req: bytes) -> str | None:
    dids = request_dids(req)
    if not dids:
        return None
    parts = []
    for did in dids:
        info = DIDS.get(did)
        if info is None:
            parts.append(f"{did:04X} (unknown)")
        else:
            parts.append(f"{did:04X} {info[0]} ({info[1]} B)")
    return ", ".join(parts)


def describe_read_did_response(req: bytes, resp: bytes) -> str:
    out = []
    req_pos = 1
    resp_pos = 1
    while req_pos + 2 <= len(req):
        did = int.from_bytes(req[req_pos:req_pos + 2], "big")
        if resp[resp_pos:resp_pos + 2] != req[req_pos:req_pos + 2]:
            return "unexpected response (DID mismatch)"
        resp_pos += 2
        info = DIDS.get(did)
        if info is None:
            return "unexpected response (unknown DID)"
        name, size = info
        value = resp[resp_pos:resp_pos + size]
        if len(value) != size:
            return "unexpected response (truncated DID value)"
        out.append(f"{did:04X} {name}={value.hex(' ')}")
        resp_pos += size
        req_pos += 2
    if resp_pos != len(resp):
        return "unexpected response (trailing bytes)"
    return "positive response: " + "; ".join(out)


def describe_response(req: bytes, resp: bytes) -> str:
    if resp[0] == req[0] + 0x40:
        if req[0] == 0x22 and len(req) >= 3:
            return describe_read_did_response(req, resp)
        if req[0] == 0x2E and len(req) >= 3:
            if resp[1:3] != req[1:3]:
                return "unexpected response (DID mismatch)"
            return f"positive response: {req[1:3].hex(' ')}"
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


def run_request(bus: can.BusABC, req: bytes):
    print(f"request:  {req.hex(' ')}")
    dids = describe_request(req)
    if dids is not None:
        print(f"dids:     {dids}")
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

    try:
        resp = recv_isotp(bus, RX, TX)
    except TimeoutError:
        print("response: <timeout>")
        return
    print(f"response: {resp.hex(' ')}")
    print(f"status:   {describe_response(req, resp)}")


def main():
    if len(sys.argv) < 2:
        raise SystemExit(
            "usage: uv run uds_raw <hex request... | scenario file>"
        )

    steps = build_steps(sys.argv[1:])
    bus = can.Bus(interface="socketcan", channel="vcan0")
    try:
        for kind, value in steps:
            if kind == "sleep":
                time.sleep(value)
            else:
                run_request(bus, value)
    finally:
        bus.shutdown()


if __name__ == "__main__":
    main()
