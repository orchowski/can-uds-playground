import isotp
from can import BusABC

from uds_isotp.consts import RX, TX


def __make_socket(bus: BusABC, tx_id: int, rx_id: int) -> isotp.socket:
    address = isotp.Address(
        isotp.AddressingMode.Normal_11bits,
        txid=tx_id,
        rxid=rx_id,
    )
    sock = isotp.socket()
    sock.set_opts(txpad=0x00)
    sock.settimeout(5.0)
    sock.bind(bus.channel, address)
    return sock


def sendIsotpPayload(bus: BusABC, payload: bytes, tx_id: int = TX, rx_id: int = RX):
    print(f"full payload length {len(payload)}B")
    print(f"TX {tx_id:03X}# {payload.hex()}")

    sock = __make_socket(bus, tx_id, rx_id)
    try:
        sock.send(payload)
    finally:
        sock.close()


def listen(bus: BusABC, tx_id: int = TX, rx_id: int = RX) -> bytes:
    sock = __make_socket(bus, rx_id, tx_id)
    try:
        payload = sock.recv()
    finally:
        sock.close()

    print(f"total message: {payload.hex()}")
    bus.shutdown()
    return payload
