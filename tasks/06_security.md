# Task 6 — SecurityAccess (0x27): Seed & Key

## Goal

Understand the challenge–response mechanism and the security error codes
(attempt counter, time delay). This is the "gate" to write operations.

## Prerequisites

- Task 5 completed (you know that writing requires `unlocked`).

## Theory

- Even/odd sub-functions: `01` requestSeed (odd),
  `02` sendKey (even = seed+1 → a challenge/response pair).
- Flow: the tester asks for a seed (`27 01`) → the ECU returns a random seed →
  the tester computes the key → sends it (`27 02 <key>`) → the ECU verifies → `unlocked`.
- Here the key = `HMAC-SHA256(secret, seed)[:8]` (in a real ECU the algorithm is secret).
- Errors:
  - a key with no prior seed → `0x24` requestSequenceError,
  - wrong key → `0x35` invalidKey,
  - attempts exceeded (e.g. 3) → `0x36` exceededNumberOfAttempts,
  - then a time delay (e.g. 10 s) → `0x37` requiredTimeDelayNotExpired,
  - an operation without unlocking → `0x33` securityAccessDenied.
- Security is available only in extended (`27 01` in default → `0x7F`).

## Steps

1. State and secret:
   ```python
   SECRET = b"eol-can-secret"
   MAX_ATTEMPTS = 3
   LOCKOUT_S = 10
   ```
2. `27 01` — generate the seed:
   ```python
   @handler(0x27)
   def security_access(req):
       sub = req[1]
       if ecu.session != 0x03:
           raise UdsError(0x7F)
       if sub == 0x01:
           check_lockout()
           ecu.seed = os.urandom(8)
           return bytes([0x67, 0x01]) + ecu.seed
       if sub == 0x02:
           return verify_key(req[2:])
       raise UdsError(0x12)
   ```
3. `27 02` — verify the key:
   ```python
   def verify_key(key):
       if ecu.seed is None:
           raise UdsError(0x24)              # key without seed
       expected = hmac.new(SECRET, ecu.seed, hashlib.sha256).digest()[:8]
       if key == expected:
           ecu.unlocked = True
           ecu.seed = None
           ecu.attempts = 0
           return bytes([0x67, 0x02])
       ecu.attempts += 1
       ecu.seed = os.urandom(8)             # new seed after a failed attempt
       if ecu.attempts >= MAX_ATTEMPTS:
           ecu.lockout_until = time.monotonic() + LOCKOUT_S
           raise UdsError(0x36)
       raise UdsError(0x35)
   ```
4. Reset the lockout/rights in `0x10 01` and `0x11 01`.

## Codes / bytes

| Request | Response | Condition |
|---|---|---|
| `27 01` (default) | `7F 27 7F` | wrong session |
| `27 01` (ext) | `67 01 <8B seed>` | OK |
| `27 02 <bad key>` | `7F 27 35` | wrong key |
| `27 02 <key>` no seed | `7F 27 24` | wrong order |
| 3× bad key | `7F 27 36` | attempts exceeded |
| attempt during lockout | `7F 27 37` | lockout still running |
| `27 02 <good key>` | `67 02` | unlocked |

## Definition of done

- The full loop seed → HMAC → key → `unlocked`; the subsequent `2E F1 90` succeeds.
- A bad key 3× triggers `0x36`, and an attempt during the lockout triggers `0x37`.
- `10 01` and the S3 timeout lock access again.

## Pitfalls

- After a failed attempt the ECU **generates a new seed** — the client must request it again.
- The lockout is measured with `time.monotonic()`, not the wall clock.
- Keep `secret` in one place shared by `ecu_sim.py` and `uds_raw.py`.
