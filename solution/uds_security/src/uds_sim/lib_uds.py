import hashlib
import hmac

from uds_sim.consts import SECURITY_SECRET


def sid(payload: bytes) -> int:
    return payload[0]


def security_key(seed: bytes) -> bytes:
    return hmac.new(SECURITY_SECRET, seed, hashlib.sha256).digest()[:8]
