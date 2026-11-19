import can
from can import BusABC

from uds_isotp.consts import RX, TX
from uds_isotp.lib import listen
from uds_isotp.lib_kernel import listen as listenKernel


def some_bitops(msg: BusABC):
    resp_mask = 0b00001000
    if msg.arbitration_id & resp_mask == 0:
        print("It's a request!")
    if msg.arbitration_id & resp_mask == 8:
        print("It's a response!")


def main():
    bus = can.Bus(interface="socketcan", channel="vcan0")
    print("ECU listens on 0x7E0...")
    # payload = listen(bus, TX, RX)
    payload = listenKernel(bus, TX, RX)
    print(f"decoded message: {payload.decode('ascii', errors='replace')}")


if __name__ == "__main__":
    main()
