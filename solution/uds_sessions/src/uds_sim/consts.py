from enum import IntEnum

TX = 0x7E0
RX = 0x7E8

NEGATIVE_RESPONSE = 0x7F


class Nrc(IntEnum):
    SERVICE_NOT_SUPPORTED = 0x11
