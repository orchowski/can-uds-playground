# CHEATSHEET — CAN / ISO-TP / UDS

Quick reference for the whole project. Keep it open next to `tasks/`.

---

## 1. Layers

| Layer | Standard             | What it does                                          |
| ----- | -------------------- | ----------------------------------------------------- |
| L1/L2 | CAN 2.0              | bus, frames, arbitration, max 8 B of data             |
| L3/L4 | ISO 15765-2 (ISO-TP) | segmentation of >8 B, flow control                    |
| L7    | ISO 14229 (UDS)      | diagnostic services (sessions, read/write, security…) |

---

## 2. CAN frame

can-utils format: `ID#DATA` (hex), e.g. `7E0#1003`.

- `7E0` = standard arbitration ID (11 bit).
- `1003` = 2 bytes of data: `10`, `03`.
- DLC (Data Length Code) = number of data bytes.
- Classic CAN: 0–8 B. Pad to 8 B by appending `00`, e.g. `7E0#1003000000000000`.

Addresses in this project:

| Direction               | CAN ID  |
| ----------------------- | ------- |
| tester → ECU (request)  | `0x7E0` |
| ECU → tester (response) | `0x7E8` |

---

## 3. ISO-TP — PCI byte (Protocol Control Information)

Byte 0 (called PCI) encodes the frame type in the upper nibble:

| Type                    | Byte 0 | Layout         | Meaning                                                  |
| ----------------------- | ------ | -------------- | -------------------------------------------------------- |
| Single Frame (SF)       | `0x0L` | `0L d1..dL`    | L = length (1–7)                                         |
| First Frame (FF)        | `0x1H` | `1H L1 d1..d6` | H = high nibble of length, L1 = low byte of length       |
| Consecutive Frame (CF)  | `0x2N` | `2N d1..d7`    | N = sequence number (0–15, wraps)                        |
| Flow Control (FC)       | `0x3F` | `3F BS STmin`  | F = status, BS = BlockSize, STmin = separation time      |

**FC statuses (F):** `0` = CTS (Continue To Send), `1` = WT (Wait), `2` = OVFLW (overflow).

**Example: 17-byte payload**

Payload: `WDB123456789012345` (17 ASCII chars).

1. FF: `10 11` + first 6 B → `10 11 57 44 42 31 32 33` (`57`=`W`, `44`=`D`, `42`=`B`, `31`=`1`, `32`=`2`, `33`=`3`)
2. FC from the receiver: `30 00 00` (CTS, no blocks, STmin=0)
3. CF1: `21` + next 7 B → `21 34 35 36 37 38 39 30`
4. CF2: `22` + last 4 B + pad → `22 31 32 33 34 00 00 00`

Number of CFs = ceil((length − 6) / 7) = ceil(11 / 7) = 2.

Rules:

- The sequence number in CF starts at `1` after FF and grows mod 16 (…14, 15, 0, 1…).
- Pad after the last byte to 8 B (here `00`).
- BS = 0 → the sender does not wait for further FC. STmin = 0 → no forced gap.

---

## 4. UDS — service SIDs

| SID    | Service                    | Sub-functions                                                      |
| ------ | -------------------------- | ------------------------------------------------------------------ |
| `0x10` | DiagnosticSessionControl   | `01` default, `02` programming, `03` extended                      |
| `0x11` | ECUReset                   | `01` hardReset, `02` keyOffOnReset, `03` softReset                 |
| `0x14` | ClearDiagnosticInformation | — (3-B groupOfDTC)                                                 |
| `0x19` | ReadDTCInformation         | `01` countByMask, `02` byStatusMask, `04` snapshot, `0A` supported |
| `0x22` | ReadDataByIdentifier       | — (DIDs)                                                           |
| `0x27` | SecurityAccess             | `01` requestSeed, `02` sendKey                                     |
| `0x2E` | WriteDataByIdentifier      | — (DID + data)                                                     |
| `0x31` | RoutineControl             | `01` start, `02` stop, `03` requestResults                         |
| `0x3E` | TesterPresent              | `00` (bit `0x80` = suppress)                                       |
| `0x7F` | NegativeResponse           | — (SID + NRC)                                                      |

Positive response = SID + `0x40`:
`0x10`→`0x50`, `0x11`→`0x51`, `0x14`→`0x54`, `0x19`→`0x59`,
`0x22`→`0x62`, `0x27`→`0x67`, `0x2E`→`0x6E`, `0x31`→`0x71`, `0x3E`→`0x7E`.

Negative response: `7F <SID> <NRC>`, e.g. `7F 2E 33`.

---

## 5. NRC — Negative Response Codes

| NRC    | Name                                     | When                             |
| ------ | ---------------------------------------- | -------------------------------- |
| `0x10` | generalReject                            | general rejection                |
| `0x11` | serviceNotSupported                      | unknown service                  |
| `0x12` | subFunctionNotSupported                  | service known, wrong sub-function|
| `0x13` | incorrectMessageLengthOrInvalidFormat    | wrong request length             |
| `0x14` | responseTooLong                          | response too long                |
| `0x21` | busyRepeatRequest                        | busy                             |
| `0x22` | conditionsNotCorrect                     | conditions not met               |
| `0x24` | requestSequenceError                     | wrong order (e.g. key without seed) |
| `0x31` | requestOutOfRange                        | unknown DID / routine / range    |
| `0x33` | securityAccessDenied                     | unlock required                  |
| `0x35` | invalidKey                               | wrong key                        |
| `0x36` | exceededNumberOfAttempts                 | number of attempts exceeded      |
| `0x37` | requiredTimeDelayNotExpired              | time delay still running         |
| `0x70` | uploadDownloadNotAccepted                | flash not allowed                |
| `0x78` | requestCorrectlyReceived-ResponsePending | "wait, I'm working"              |
| `0x7E` | subFunctionNotSupportedInActiveSession   | wrong sub-function in this session |
| `0x7F` | serviceNotSupportedInActiveSession       | wrong service in this session    |

Used in the project: `11, 12, 13, 22, 24, 31, 33, 35, 36, 37, 78, 7F`.

---

## 6. DID — Data Identifiers

| DID    | Meaning                                            | Size       |
| ------ | -------------------------------------------------- | ---------- |
| `F186` | ActiveDiagnosticSession                            | 1 B        |
| `F187` | VehicleManufacturerSparePartNumber                 | ASCII      |
| `F191` | VehicleManufacturerECUHardwareNumber / SW version  | ASCII      |
| `F190` | VIN (VehicleIdentificationNumber)                  | 17 B ASCII |

A DID is 2 bytes. `0x2E F1 90 <data>` writes, `0x22 F1 90` reads.

---

## 7. UDS timers

| Timer     | Meaning                             | Value in the project |
| --------- | ----------------------------------- | -------------------- |
| P2server  | max ECU response time               | 50 ms (`00 32`)      |
| P2*server | max time after `0x78`               | 5000 ms (`01 F4`)    |
| S3server  | inactivity → reset to default       | 5000 ms              |

The ECU returns P2/P2* in the positive response to `0x10`:
`50 <sub> 00 32 01 F4`.

---

## 8. DTC — status byte (bits)

| Bit | Name                               |
| --- | ---------------------------------- |
| 0   | testFailed                         |
| 1   | testFailedThisOperationCycle       |
| 2   | pendingDTC                         |
| 3   | confirmedDTC                       |
| 4   | testNotCompletedSinceLastClear     |
| 5   | testFailedSinceLastClear           |
| 6   | testNotCompletedThisOperationCycle |
| 7   | warningIndicatorRequested          |

Example: status `0x09` = `0000 1001` = testFailed (bit 0) + confirmedDTC (bit 3).

DTC record format (reportDTCByStatusMask): 3 B code (High/Mid/Low) + 1 B status.

Example codes: `U0100`, `B1234`.
In the project we keep codes as 3 hex bytes, e.g. `C0 10 00` for `U0100`.

---

## 9. Diagnostic commissioning sequence (example)

```
10 03                    -> 50 03 00 32 01 F4     # extended session
27 01                    -> 67 01 <8B seed>        # request seed
27 02 <8B key>           -> 67 02                  # key = HMAC-SHA256(secret, seed)[:8]
2E F1 90 <17B VIN>       -> 6E F1 90               # write VIN
22 F1 90                 -> 62 F1 90 <17B VIN>     # control read
19 02 FF                 -> 59 02 FF <n> <DTC...>  # read DTCs
14 FF FF FF              -> 54                     # clear DTCs
31 01 FF 01              -> 7F 31 78 (pending) ... 71 01 FF 01 00  # routine
```
