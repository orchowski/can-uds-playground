import isotp
from can import BusABC

from uds_sim.consts import RX, TX


def __make_socket(
    bus: BusABC, tx_id: int, rx_id: int, timeout: float = 5.0
) -> isotp.socket:
    address = isotp.Address(
        isotp.AddressingMode.Normal_11bits,
        txid=tx_id,
        rxid=rx_id,
    )
    sock = isotp.socket()
    sock.set_opts(txpad=0x00)
    sock.settimeout(timeout)
    sock.bind(bus.channel, address)
    return sock


def send_isotp(bus: BusABC, payload: bytes, tx_id: int = TX, rx_id: int = RX):
    sock = __make_socket(bus, tx_id, rx_id)
    try:
        sock.send(payload)
    finally:
        sock.close()


def recv_isotp(
    bus: BusABC, tx_id: int = TX, rx_id: int = RX, timeout: float = 5.0
) -> bytes:
    sock = __make_socket(bus, rx_id, tx_id, timeout)
    try:
        return bytes(sock.recv())
    finally:
        sock.close()
