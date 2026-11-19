import can

from uds_sim.consts import RX, TX
from uds_sim.lib_kernel import recv_isotp, send_isotp

HANDLERS = {}


def handler(sid):
    def deco(fn):
        HANDLERS[sid] = fn
        return fn

    return deco


class UdsError(Exception):
    def __init__(self, nrc: int):
        super().__init__(f"NRC 0x{nrc:02X}")
        self.nrc = nrc


def handle(req: bytes) -> bytes | None:
    # TODO: pusty request -> None
    # TODO: nieznany SID -> bytes([0x7F, sid, 0x11])
    # TODO: wywołaj handler; przy UdsError -> bytes([0x7F, sid, e.nrc])
    raise NotImplementedError("dyspozytor UDS - do uzupełnienia")


# TODO: TesterPresent
# @handler(0x3E)
# def tester_present(req: bytes) -> bytes:
#     return bytes([0x7E, req[1]])


def main():
    bus = can.Bus(interface="socketcan", channel="vcan0")
    print(f"ECU listens on 0x{TX:03X}...")
    try:
        while True:
            try:
                req = recv_isotp(bus, TX, RX)
            except TimeoutError:
                continue
            print(f"request:  {req.hex(' ')}")
            resp = handle(req)
            if resp is not None:
                print(f"response: {resp.hex(' ')}")
                send_isotp(bus, resp, RX, TX)
    except KeyboardInterrupt:
        pass
    finally:
        bus.shutdown()


if __name__ == "__main__":
    main()
