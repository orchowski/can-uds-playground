import time
from enum import IntEnum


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


def handle_tester_present(payload: bytes) -> bytes:
    return bytes.fromhex("7E00")


def handle_diagnostic_session_control(payload: bytes) -> bytes:
    return bytes.fromhex("7E00")


def handle_sessions_expiration(ttl=5):
    if state.session.type == SessionType.DEFAULT:
        return

    if state.session.waits_for() > ttl:
        state.session = UdsSession(SessionType.DEFAULT)
        print("Session timeout - turning back to default")
