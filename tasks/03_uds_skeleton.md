# Task 3 — UDS server skeleton + negative responses (L7)

## Goal

Build a UDS dispatcher: it recognizes the SID, calls a handler, and returns SID+0x40
or `7F <SID> <NRC>`. Understand the standard shape of every exchange.

## Prerequisites

- Task 2 completed (you have `recv_isotp`/`send_isotp` in `ecu_sim.py`).

## Theory

- Request: `<SID> [<subfunction>] [<data>]`.
- Positive response: `<SID+0x40> [...]`.
- Negative: `7F <SID> <NRC>`.
- Unknown SID → `0x11` serviceNotSupported.
- Known SID, wrong length → `0x13` incorrectMessageLengthOrInvalidFormat.
- An "empty" service for testing: `0x3E` TesterPresent (`3E 00` → `7E 00`).

## Steps

1. In `ecu_sim.py` add the dispatcher structure:
   ```python
   HANDLERS = {}

   def handler(sid):
       def deco(fn):
           HANDLERS[sid] = fn
           return fn
       return deco

   @handler(0x3E)
   def tester_present(req):
       return bytes([0x7E, req[1]])   # echo the subfunction
   ```
2. Add the handling loop:
   ```python
   def handle(req: bytes) -> bytes:
       if not req:
           return None
       sid = req[0]
       fn = HANDLERS.get(sid)
       if fn is None:
           return bytes([0x7F, sid, 0x11])      # serviceNotSupported
       try:
           return fn(req)
       except UdsError as e:
           return bytes([0x7F, sid, e.nrc])
   ```
3. Define the exception and an NRC helper:
   ```python
   class UdsError(Exception):
       def __init__(self, nrc): self.nrc = nrc
   ```
4. In `uds_raw.py`: send `3E00` → expect `7E 00`; send `1003` (not handled yet)
   → expect `7F 10 11`.

## Codes / bytes

| Request | Response   | Meaning                          |
| ------- | ---------- | -------------------------------- |
| `3E 00` | `7E 00`    | TesterPresent OK                 |
| `10 03` | `7F 10 11` | (for now) service not supported  |
| `99`    | `7F 99 11` | unknown service                  |

## Definition of done

- The dispatcher works: known SIDs call a handler, unknown ones get `7F .. 11`.
- `0x3E 00` returns `7E 00`.

## Pitfalls

- Keep NRCs as constants (e.g. `NRC_SNS = 0x11`), not magic numbers in the code.
- Watch out for `0x7F`: it is both the SID of a negative response and the NRC `0x7F`
  (serviceNotSupportedInActiveSession) — don't mix up the context.
