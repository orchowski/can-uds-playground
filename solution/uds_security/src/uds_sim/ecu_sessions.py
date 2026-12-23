import os
import time
from enum import IntEnum

from uds_sim.consts import DIDS, Nrc
from uds_sim.ecu_nvm import load_nvm, save_nvm
from uds_sim.lib_uds import security_key

MAX_ATTEMPTS = 3
LOCKOUT_S = 10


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
    unlocked: bool
    seed: bytes | None
    attempts: int
    lockout_until: float | None

    def __init__(self, session: UdsSession):
        self.session = session
        self.unlocked = False
        self.seed = None
        self.attempts = 0
        self.lockout_until = None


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
    if sub == SessionType.DEFAULT:
        reset_security()
    print(f"session {state.session.type}")
    #             +x40,sess, max resp t, timeout
    #                           2B           2B
    return bytes([0x50, sub, 0x00, 0x32, 0x01, 0xF4])


def handle_read_data_by_id(payload: bytes) -> bytes:
    state.session.touch()
    dids = [list(payload[i : i + 2]) for i in range(1, len(payload), 2)]
    if not dids or any(len(did) != 2 for did in dids):
        raise UdsError(Nrc.INCORRECT_MESSAGE_LENGTH_OR_INVALID_FORMAT)
    memory = load_nvm()
    out = bytearray([0x62])
    for did in dids:
        did_int = int.from_bytes(did, "big")
        info = DIDS.get(did_int)
        if info is None:
            raise UdsError(Nrc.REQUEST_OUT_OF_RANGE)
        name, size = info
        value = memory[name]
        if isinstance(value, int):
            value = value.to_bytes(size, "big")
        else:
            value = value.encode("ascii")
        if len(value) != size:
            raise UdsError(Nrc.REQUEST_OUT_OF_RANGE)
        out += did_int.to_bytes(2, "big") + value
    return bytes(out)


def handle_write_data_by_id(payload: bytes) -> bytes:
    state.session.touch()
    print(f"session used for write : {state.session.type}")
    if len(payload) < 3:
        raise UdsError(Nrc.INCORRECT_MESSAGE_LENGTH_OR_INVALID_FORMAT)
    did = int.from_bytes(payload[1:3], "big")
    info = DIDS.get(did)
    if info is None:
        print("no did")
        raise UdsError(Nrc.REQUEST_OUT_OF_RANGE)
    name, size = info
    value = payload[3:]
    if did == 0xF190:
        if state.session.type != SessionType.EXTENDED:
            raise UdsError(Nrc.SERVICE_NOT_SUPPORTED_IN_ACTIVE_SESSION)
        if not state.unlocked:
            raise UdsError(Nrc.SECURITY_ACCESS_DENIED)
        if len(value) != size:
            raise UdsError(Nrc.INCORRECT_MESSAGE_LENGTH_OR_INVALID_FORMAT)
        nvm = load_nvm()
        nvm[name] = value.decode("ascii")
        save_nvm(nvm)
    return bytes([0x6E]) + did.to_bytes(2, "big")


def reset_security():
    state.unlocked = False
    state.seed = None
    state.attempts = 0
    state.lockout_until = None


def check_lockout():
    if state.lockout_until is None:
        return
    if time.monotonic() < state.lockout_until:
        raise UdsError(Nrc.REQUIRED_TIME_DELAY_NOT_EXPIRED)
    state.lockout_until = None
    state.attempts = 0


def verify_key(key: bytes) -> bytes:
    if state.seed is None:
        raise UdsError(Nrc.REQUEST_SEQUENCE_ERROR)
    if key == security_key(state.seed):
        state.unlocked = True
        state.seed = None
        state.attempts = 0
        return bytes([0x67, 0x02])
    state.attempts += 1
    state.seed = os.urandom(8)
    if state.attempts >= MAX_ATTEMPTS:
        state.lockout_until = time.monotonic() + LOCKOUT_S
        raise UdsError(Nrc.EXCEEDED_NUMBER_OF_ATTEMPTS)
    raise UdsError(Nrc.INVALID_KEY)


def handle_security_access(payload: bytes) -> bytes:
    state.session.touch()
    if len(payload) < 2:
        raise UdsError(Nrc.INCORRECT_MESSAGE_LENGTH_OR_INVALID_FORMAT)
    if state.session.type != SessionType.EXTENDED:
        raise UdsError(Nrc.SERVICE_NOT_SUPPORTED_IN_ACTIVE_SESSION)
    sub = payload[1]
    if sub == 0x01:
        check_lockout()
        state.seed = os.urandom(8)
        return bytes([0x67, 0x01]) + state.seed
    if sub == 0x02:
        check_lockout()
        return verify_key(payload[2:])
    raise UdsError(Nrc.SUB_FUNCTION_NOT_SUPPORTED)


def handle_sessions_expiration(ttl=5):
    if state.session.type == SessionType.DEFAULT:
        return

    if state.session.waits_for() > ttl:
        state.session = UdsSession(SessionType.DEFAULT)
        reset_security()
        print("Session timeout - turning back to default")
