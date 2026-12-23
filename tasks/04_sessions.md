# Task 4 — Sessions and keep-alive (0x10, 0x3E, S3 timer)

## Goal

Understand that **the ECU controls the rights and the "life" of a session**, and the
tester must keep the session alive. Learn about the suppressPosRspMsgIndicationBit.

## Prerequisites

- Task 3 completed.

## Theory

- `0x10 DiagnosticSessionControl` switches the session:
  - `01` default, `02` programming, `03` extended.
- The positive response includes the P2 and P2* times:
  `50 <sub> <P2 hi> <P2 lo> <P2* hi> <P2* lo>` = `50 03 00 32 01 F4`,
  where P2 = 0x0032 = 50 ms, P2* = 0x01F4 = 5000 ms.
- **S3server timer** (5000 ms): inactivity → automatic return to the default session
  and security is locked again.
- `0x3E TesterPresent`: `00`; bit `0x80` (`3E 80`) = **suppressPosRsp** → no
  response, but the timer still resets.
- An exchange that doesn't fit the session → `0x7F <SID> 0x7F` (serviceNotSupportedInActiveSession).

## Steps

1. Add ECU state:
   ```python
   class Ecu:
       def __init__(self):
           self.session = 0x01
           self.unlocked = False
           self.last_activity = time.monotonic()
   ```
2. Implement `0x10`:
   ```python
   @handler(0x10)
   def session_control(req):
       sub = req[1]
       if sub not in (0x01, 0x02, 0x03):
           raise UdsError(0x12)                       # subFunctionNotSupported
       ecu.session = sub
       if sub == 0x01:                                 # back to default
           ecu.unlocked = False
       return bytes([0x50, sub, 0x00, 0x32, 0x01, 0xF4])
   ```
3. `0x3E` with suppress handling:
   ```python
   @handler(0x3E)
   def tester_present(req):
       sub = req[1]
       reset_s3()
       if sub & 0x80:
           return None                                 # no response
       return bytes([0x7E, sub & 0x7F])
   ```
4. In the main loop watch the S3 timer (check every ~100 ms):
   ```python
   if time.monotonic() - ecu.last_activity > 5.0:
       ecu.session = 0x01
       ecu.unlocked = False
   ```
5. Reset `last_activity` in `handle()` for every valid request.

## Codes / bytes

| Request | Response |
|---|---|
| `10 01` | `50 01 00 32 01 F4` |
| `10 03` | `50 03 00 32 01 F4` |
| `10 07` | `7F 10 12` |
| `3E 00` | `7E 00` |
| `3E 80` | (no response) |

## Definition of done

- Switching `10 01` ↔ `10 03` works; `10 07` → `7F 10 12`.
- After >5 s of silence the ECU returns to default (visible in the server log).
- `3E 80` generates no response but resets the timer.

## Pitfalls

- Sleeping in the main loop blocks recv — use `recv(timeout=0.1)` in a loop.
- Don't forget to lock `security` when returning to the default session.
- P2/P2* are the ECU's declaration; the tester sets its own timeouts based on them.
