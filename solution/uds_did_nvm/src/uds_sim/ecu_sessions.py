import time
from enum import IntEnum

from uds_sim.consts import DIDS, Nrc


class UdsError(Exception):
    def __init__(self, nrc: int):
        super().__init__(f"NRC 0x{nrc:02X}")
        self.nrc = nrc


class SessionType(IntEnum):
    DEFAULT = 0x01
    PROGRAMMING = 0x02
    EXTENDED = 0x03


class UdsSession:
    type: SessionType
    last_active: float

    def __init__(self, type: SessionType):
        self.type = type
        self.last_active = time.monotonic()

    def waits_for(self) -> float:
        return time.monotonic() - self.last_active

    def touch(self):
        self.last_active = time.monotonic()


class StateHolder:
    session: UdsSession

    def __init__(self, session: UdsSession):
        self.session = session


state = StateHolder(UdsSession(SessionType.DEFAULT))


def handle_tester_present(payload: bytes) -> bytes | None:
    if len(payload) < 2:
        raise UdsError(Nrc.INCORRECT_MESSAGE_LENGTH_OR_INVALID_FORMAT)
    state.session.touch()
    sub = payload[1]
    if sub & 0x80:
        return None
    return bytes([0x7E, sub & 0x7F])


def handle_diagnostic_session_control(payload: bytes) -> bytes:
    if len(payload) < 2:
        raise UdsError(Nrc.INCORRECT_MESSAGE_LENGTH_OR_INVALID_FORMAT)
    sub = payload[1]
    if sub not in [session_type.value for session_type in SessionType]:
        raise UdsError(Nrc.SUB_FUNCTION_NOT_SUPPORTED)
    state.session = UdsSession(SessionType(sub))
    #             +x40,sess, max resp t, timeout
    #                           2B           2B
    return bytes([0x50, sub, 0x00, 0x32, 0x01, 0xF4])


def handle_sessions_expiration(ttl=5):
    if state.session.type == SessionType.DEFAULT:
        return

    if state.session.waits_for() > ttl:
        state.session = UdsSession(SessionType.DEFAULT)
        print("Session timeout - turning back to default")
