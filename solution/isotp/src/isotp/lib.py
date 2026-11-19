import time
from itertools import batched

import can
from can import BusABC

from isotp.consts import RX, TX


def __isotp_f_header(payloadLength, isSingle=False):
    id = "0" if isSingle else "1"
    return bytes.fromhex(
        f"{id}{payloadLength:01X}" if isSingle else f"{id}{payloadLength:03X}"
    )


def sendIsotpPayload(bus: BusABC, payload: bytes, tx_id: int = TX, rx_id: int = RX):
    payloadLength = len(payload)
    print(f"full payload length {len(payload)}B")
    print(f"TX {tx_id:03X}# {payload.hex()}")

    isSingleFrameMessage = payloadLength <= 7

    if isSingleFrameMessage:
        data = __isotp_f_header(payloadLength, isSingle=True) + payload
        bus.send(can.Message(arbitration_id=tx_id, data=data, is_extended_id=False))
        for msg in bus:
            if msg.arbitration_id == rx_id:
                print(f"RX {msg.arbitration_id:03X}# {msg.data.hex()}")
                break
    else:
        data = __isotp_f_header(payloadLength) + payload[:6]
        remainingPayload = payload[6:]
        bus.send(can.Message(arbitration_id=tx_id, data=data, is_extended_id=False))
        wait_for_fc(bus, rx_id)
        for i,chunk in enumerate(batched(remainingPayload, 7)):
            chunk_id =(i+1) % 16 # +1 because first is already sent with FF, and %16 because of single nibble
            data_chunk = bytes([ 2<<4 | (chunk_id & 0x0F)]) + bytes(chunk) + bytes([0]*(7-len(chunk)))
            print(f"chunk: {chunk_id}#{data_chunk.hex()}") 
            bus.send(can.Message(arbitration_id=tx_id, data=data_chunk, is_extended_id=False))


# FC stands for flow control - waiting for datatransfer approval
def wait_for_fc(bus, rx_id, timeout=1.0):
    deadline = time.monotonic() + timeout
    while (left := deadline - time.monotonic()) > 0:
        msg = bus.recv(timeout=left)
        if msg is None:
            break
        if msg.arbitration_id != rx_id or len(msg.data) < 3: # it can be that there si a padding with additional zeros 00 00 - in that case we can rely only on less than 3
            print("not a FC - wrong arbitration id")
            continue
        if (msg.data[0] >> 4) != 0x3:      # >> 4 removes lower nibble (half of the byte) so we're checking first from the left this way - FC starts from 3 :)
            print("not a FC - wrong message size id")
            continue
        if (msg.data[0] & 0x0F != 0):
            raise NotImplementedError("BS other than 0 is not supported")
        return msg.data[0] & 0x0F, msg.data[1], msg.data[2]   # status, BS, STmin
    raise TimeoutError("no Flow Control message ://")
