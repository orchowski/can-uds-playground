import sys

import can

from first_frame.consts import RX, TX


def main():
    payload = bytes.fromhex(sys.argv[1])  # eg. "1003"
    bus = can.Bus(interface="socketcan", channel="vcan0")
    bus.send(can.Message(arbitration_id=TX, data=payload, is_extended_id=False))
    print(f"TX 7E0# {payload.hex()}")
    for msg in bus:  # waiting for response
        if msg.arbitration_id == RX:
            print(f"RX {msg.arbitration_id:03X}# {msg.data.hex()}")
            break
    bus.shutdown()
