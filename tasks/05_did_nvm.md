# Task 5 — DID: read and write (0x22 / 0x2E) + NVM

## Goal

Understand addressing data via DIDs, multi-DID reads, and the access rules for
writing. Add "non-volatile memory" (an EEPROM/flash emulation).

## Prerequisites

- Task 4 completed (sessions and locking work).

## Theory

- A DID is 2 bytes. `0x22` can read **multiple** DIDs in a single request.
- `0x2E` writes one DID; write protection is based on session and security.
- VIN (`F190`, 17 B ASCII) requires extended + unlock (protects against
  unauthorized changes to the body number).
- Unknown DID on `0x22`/`0x2E` → `0x31` requestOutOfRange.
- Wrong length on `0x2E` → `0x13`.

## Steps

1. Define the DID table:
   ```python
   DIDS = {
       0xF186: ("session",    1),
       0xF187: ("supplier",   None),   # ASCII
       0xF191: ("sw_version", None),   # ASCII
       0xF190: ("vin",        17),
   }
   ```
2. NVM in `ecu_nvm.json`:
   ```python
   def load_nvm():
       try:
           return json.load(open("ecu_nvm.json"))
       except FileNotFoundError:
           return {"vin": "WDB00000000000000"}
   ```
3. Implement `0x22`:
   ```python
   @handler(0x22)
   def read_did(req):
       out = bytearray([0x62])
       for i in range(1, len(req), 2):
           did = int.from_bytes(req[i:i+2], "big")
           if did not in DIDS:
               raise UdsError(0x31)
           out += did.to_bytes(2, "big") + draft_value(did)
       return bytes(out)
   ```
4. Implement `0x2E` with access control:
   ```python
   @handler(0x2E)
   def write_did(req):
       did = int.from_bytes(req[1:3], "big")
       val = req[3:]
       if did not in DIDS:
           raise UdsError(0x31)
       if did == 0xF190:
           if ecu.session != 0x03:
               raise UdsError(0x7F)      # serviceNotSupportedInActiveSession
           if not ecu.unlocked:
               raise UdsError(0x33)      # securityAccessDenied
           if len(val) != 17:
               raise UdsError(0x13)
           ecu.nvm["vin"] = val.decode("ascii")
           save_nvm(ecu.nvm)
       return bytes([0x6E]) + did.to_bytes(2, "big")
   ```

## Codes / bytes

| Request                          | Response                    | Condition     |
| -------------------------------- | --------------------------- | ------------- |
| `22 F1 90`                       | `62 F1 90 <17B>`            | always        |
| `22 F1 86 F1 90`                 | `62 F1 86 <1B> F1 90 <17B>` | multi-DID     |
| `22 12 34`                       | `7F 22 31`                  | unknown DID   |
| `2E F1 90 <17B>` (default)       | `7F 2E 7F`                  | wrong session |
| `2E F1 90 <17B>` (ext, locked)   | `7F 2E 33`                  | no security   |
| `2E F1 90 <wrong len>`           | `7F 2E 13`                  | wrong length  |
| `2E F1 90 <17B>` (ext, unlocked) | `6E F1 90`                  | OK            |

## Definition of done

- The VIN read works in every session.
- The write succeeds only in extended + unlocked; otherwise the proper NRC.
- After restarting `ecu_sim.py` the VIN survived (the `ecu_nvm.json` file).

## Pitfalls

- The order of the checks matters: unknown DID → `0x31` **before** the session check.
- Big-endian for the DID (`F1 90`, not `90 F1`).
- Multi-DID: advance the index by 2 bytes per DID correctly.
