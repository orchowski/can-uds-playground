import can

from uds_sim.consts import NEGATIVE_RESPONSE, RX, TX, Nrc
from uds_sim.ecu_sessions import (
    UdsError,
    handle_diagnostic_session_control,
    handle_read_data_by_id,
    handle_security_access,
    handle_sessions_expiration,
    handle_tester_present,
    handle_write_data_by_id,
)
from uds_sim.lib_kernel import recv_isotp, send_isotp
from uds_sim.lib_uds import sid

HANDLERS = {
    0x3E: handle_tester_present,
    0x10: handle_diagnostic_session_control,
    0x22: handle_read_data_by_id,
    0x2E: handle_write_data_by_id,
    0x27: handle_security_access,
}


def handle(uds_payload: bytes) -> bytes | None:
    if uds_payload is None or len(uds_payload) == 0:
        return None
    service_id = sid(uds_payload)
    handler = HANDLERS.get(service_id)
    try:
        if handler is None:
            return bytes([NEGATIVE_RESPONSE, service_id, Nrc.SERVICE_NOT_SUPPORTED])
        else:
            return handler(uds_payload)
    except UdsError as e:
        return bytes([NEGATIVE_RESPONSE, service_id, e.nrc])


def main():
    bus = can.Bus(interface="socketcan", channel="vcan0")
    print(f"ECU listens on 0x{TX:03X}...")
    try:
        while True:
            handle_sessions_expiration(ttl=5)
            try:
                req = recv_isotp(bus, TX, RX, timeout=0.1)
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
