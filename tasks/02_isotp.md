# Task 2 — ISO-TP by hand (L3/L4) — the most important one

## Goal

Understand ISO-TP segmentation (ISO 15765-2) by building frames **by hand** for a
payload larger than 8 bytes. Without this stage, UDS is magic.

## Prerequisites

- Task 1 completed.
- `pip install can-isotp` (useful in step 6).

## Theory

See `CHEATSHEET.md` section 3. In short: byte 0 (PCI) carries the frame type in the
upper nibble.

| Type | PCI    | Description                                            |
| ---- | ------ | ------------------------------------------------------ |
| SF   | `0x0L` | data ≤ 7 B, L = length                                 |
| FF   | `0x1H` | start of a long message, H+L1 = 12-bit length          |
| CF   | `0x2N` | continuation, N = sequence number                      |
| FC   | `0x3F` | flow control (status, BlockSize, STmin)                |

## Steps

1. Define the payload (17-B VIN): `WDB123456789012345` → ASCII:
   ```
   57 44 42 31 32 33 34 35 36 37 38 39 30 31 32 33 34 35
   ```
2. Build the **First Frame** `0x10 0x11` + the first 6 B:
   ```
   10 11 57 44 42 31 32 33
   ```
   - `0x10` = FF with nothing in the low nibble; `0x11` = 17 (0x11) = length.
   - The first data byte is `0x11`, the second `0x57` (`W`)… up to `0x33` (`3`).
3. The receiver sends **Flow Control** `30 00 00` (CTS, BS=0, STmin=0).
4. Build **Consecutive Frames** of 7 B each:
   - CF1 (SN=1): `21 34 35 36 37 38 39 30`
   - CF2 (SN=2): `22 31 32 33 34 00 00 00` (last 4 B + pad)
5. Send these frames by hand (`cansend` or `bus.send`) and watch them in `candump`.
6. Implement `send_isotp(payload)` in `uds_raw.py` and `recv_isotp()` in
   `ecu_sim.py`, then do **the same** via `can-isotp` and compare the log.
7. Write a test: send a 17-B payload, receive it back, compare with the original.

## Codes / bytes

| Frame | Bytes                     | Role                     |
| ----- | ------------------------- | ------------------------ |
| FF    | `10 11 57 44 42 31 32 33` | start, 6 B of data       |
| FC    | `30 00 00`                | permission to send       |
| CF1   | `21 34 35 36 37 38 39 30` | bytes 7–13               |
| CF2   | `22 31 32 33 34 00 00 00` | bytes 14–17 + pad        |

Hint: number of CFs = ceil((len − 6) / 7). For 17 B → ceil(11/7) = 2.

## Definition of done

- The manually sent 17-B VIN arrives in full and the whole FF/FC/CF sequence is visible in `candump`.
- You understand why SN wraps 15→0 and why there is padding.
- The `can-isotp` version produces an identical effect on the bus.

## Pitfalls

- Mixing up the nibble order in FF (`0x11` is the FULL length 17, not "1 and 1").
- No FC on the receiver side → the sender (in wait mode) never sends a CF.
- Wrong SN → the receiver drops the CF and reports a sequence error.
- Forgotten padding → a frame shorter than 8 B (works on vcan, but deviates from reality).

## Todos

### Sender (`lib.py`)

- [x] implement the single frame message
- [x] implement the FF header
- [x] send FF
- [x] waiter for FC
- [x] chunking the payload
- [x] adding padding
- [ ] hook up `wait_for_fc` before sending CF (test: no FC → `TimeoutError`)
- [ ] handle the WT (`1`) and OVFLW (`2`) statuses instead of only CTS
- [ ] (optional) respect STmin between CFs
- [ ] (optional) length > 0xFFF — FF escape with a 4-byte length

### Receiver (`listener.py` / `recv_isotp`)

- [x] SF → return the data
- [x] FF → read the 12-bit length, store the first 6 B, send FC
      `30 00 00` on `RX`
- [x] buffer and append data from CF
- [x] validate SN (`(prev + 1) & 0x0F`),
- [x] finish after `expected_len` and trim the pad (length from FF, not from DLC)
- [x] detect a new FF/SF during reassembly
- [x] timeout `N_Cr` between CFs
- [ ] (optional) FC with BS/STmin other than 0

### Verification

- [x] implementation via `can-isotp` and comparison of the sequence in `candump`

# Conclusions

- only the paddings differ; I did it a bit inconsistently because my FC has no padding but the CF does
- the implementation is simple, though it has a few things to improve to support the full standard
- kernel libraries make life much easier and are also faster — just take them and use them
