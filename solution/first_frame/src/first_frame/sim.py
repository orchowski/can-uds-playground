import can
from can import BusABC

from first_frame.consts import RX, TX


def some_bitops(msg: BusABC):
    resp_mask = 0b00001000
    if msg.arbitration_id & resp_mask == 0:
        print("It's a request!")
    if msg.arbitration_id & resp_mask == 8:
        print("It's a response!")


bus = can.Bus(interface="socketcan", channel="vcan0")
print("ECU listens on 0x7E0...")
for msg in bus:
    some_bitops(msg)
    if msg.arbitration_id == TX:
        print(f"RX {msg.arbitration_id:03X}# {msg.data.hex()}")
        if msg.data.hex() == "1003":
            print(f"Sending Response back: Extended diagnostic session switched")
            payload = bytes.fromhex("5003")
        else:
            print(f"Sending Generic Error Response back: serviceNotSupported")
            payload = bytes.fromhex(
                "7F9911"
            )  # i know it's wrong in general but i have decided to response with just something :) CAN is my goal not UDS yet
        bus.send(can.Message(arbitration_id=RX, data=payload, is_extended_id=False))
