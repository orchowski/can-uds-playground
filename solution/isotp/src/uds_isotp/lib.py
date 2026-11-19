import math
import time
from itertools import batched

import can
from can import BusABC

from uds_isotp.consts import RX, TX


def __isotp_f_header(payloadLength, isSingle=False):
    id = "0" if isSingle else "1"
    return bytes.fromhex(
        f"{id}{payloadLength:01X}" if isSingle else f"{id}{payloadLength:03X}"
    )

def __isotp_header(message: bytes)-> tuple[bool, int]:
    isSingle = (message[0] >> 4) == 0
    return isSingle,(message[0] & 0x0F) if isSingle else ((message[0] & 0x0F) << 8) | message[1]

def sendIsotpPayload(bus: BusABC, payload: bytes, tx_id: int = TX, rx_id: int = RX):
    try:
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
            for i, chunk in enumerate(batched(remainingPayload, 7)):
                chunk_id = (
                    i + 1
                ) % 16  # +1 because first is already sent with FF, and %16 because of single nibble
                data_chunk = (
                    bytes([2 << 4 | (chunk_id & 0x0F)])
                    + bytes(chunk)
                    + bytes([0] * (7 - len(chunk)))
                )
                print(f"chunk: {chunk_id}#{data_chunk.hex()}")
                bus.send(
                    can.Message(arbitration_id=tx_id, data=data_chunk, is_extended_id=False)
                )
    finally:
        bus.shutdown()


# FC stands for flow control - waiting for datatransfer approval
def wait_for_fc(bus, rx_id, timeout=1.0):
    deadline = time.monotonic() + timeout
    while (left := deadline - time.monotonic()) > 0:
        msg = bus.recv(timeout=left)
        if msg is None:
            break
        if (
            msg.arbitration_id != rx_id or len(msg.data) < 3
        ):  # it can be that there si a padding with additional zeros 00 00 - in that case we can rely only on less than 3
            print("not a FC - wrong arbitration id")
            continue
        if (
            msg.data[0] >> 4
        ) != 0x3:  # >> 4 removes lower nibble (half of the byte) so we're checking first from the left this way - FC starts from 3 :)
            print("not a FC - wrong message size id")
            continue
        if msg.data[0] & 0x0F != 0:
            raise NotImplementedError(
                "FC status unsupported - only zero is expected intentionally"
            )
        if msg.data[1] != 0:
            raise NotImplementedError("BS other than 0 is not supported")
        return msg.data[0] & 0x0F, msg.data[1], msg.data[2]  # status, BS, STmin
    raise TimeoutError("no Flow Control message ://")

def listen(bus: BusABC, tx_id: int = TX, rx_id: int = RX) -> bytes:
    try:
        bytesBuffer = bytes([])
        for msg in bus:
            if msg.arbitration_id == tx_id:
                isSingle, length = __isotp_header(msg.data)
                if isSingle:
                    bytesBuffer += msg.data[1:1 + length]
                    break
                else:
                    bus.send(can.Message(arbitration_id=rx_id, data=bytes.fromhex("300000"), is_extended_id=False)) # sends hardcoded FC 
                    bytesBuffer += msg.data[2:1 + length]
                    frames = math.ceil((length - 6)/7)
                    lastDataFrameLength = length - (7*(frames-1)) - 6
                    receivedFrames = 1
                    timeout = 1.0 * frames
                    deadline = time.monotonic() + timeout
                    while (left := deadline - time.monotonic()) > 0:
                        msg = bus.recv(timeout=left)
                        if msg.arbitration_id != tx_id:
                            print("wrong arbitration_id - skipping because receiving long data chunk")
                            continue
                        if msg.data[0] >> 4 != 2:
                            print("not a CF")
                            continue
                        if msg.data[0] & 0x0F != (receivedFrames)%16:
                            print(f"{msg.data[0] & 0x0F} invalid frames number, data corrupted {(receivedFrames + 1)%16} ")
                            raise InterruptedError(f"{msg.data[0]} invalid frames number, data corrupted {(receivedFrames + 1)%16} ")
                        else:
                            receivedFrames += 1
                            if receivedFrames == frames + 1:
                                bytesBuffer += msg.data[1:1+lastDataFrameLength]
                                break
                            bytesBuffer += msg.data[1:]
                    if time.monotonic()>deadline:
                        raise TimeoutError("time is up")
                    break

        print(f"total message: {bytesBuffer.hex()}")

        return bytesBuffer
    finally:
        bus.shutdown()
