import can
from can import BusABC

from isotp.consts import RX, TX


def some_bitops(msg: BusABC):
    resp_mask = 0b00001000
    if msg.arbitration_id & resp_mask == 0:
        print("It's a request!")
    if msg.arbitration_id & resp_mask == 8:
        print("It's a response!")



bus = can.Bus(interface="socketcan", channel="vcan0")
print("ECU listens on 0x7E0...")
for msg in bus:
    if msg.arbitration_id == TX:
        print(f"RX {msg.arbitration_id:03X}# {msg.data.hex()}")
        bus.send(can.Message(arbitration_id=RX, data=payload, is_extended_id=False))
