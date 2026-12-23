# EOL CAN/UDS Simulator — a project for learning CAN and UDS

Educational project: an ECU (controller) simulator + an automated EOL (End Of Line)
production tester, communicating over a virtual CAN bus (`vcan0`) using ISO-TP
(ISO 15765-2) and UDS (ISO 14229).

Goal: learn **from a raw CAN frame all the way to a PASS/FAIL report**, understanding
every byte and every error code. This is a purely didactic project — it has no
workplace or production context.

## Prerequisites

The project runs only on **Linux** (SocketCAN and `vcan` are required). The setup
below was verified in this repo.

### System

| Element | Minimum | Tested here |
|---|---|---|
| System | Linux with SocketCAN | Arch Linux |
| Kernel | **5.10+** (`can-isotp` module is in the kernel tree); `vcan` has been in-tree for a long time | `7.2.3-arch1-3` |
| Privileges | `sudo`/root — creating `vcan0` and `modprobe` | — |

Check the kernel modules like this:
```bash
uname -r                              # kernel version
modinfo vcan                          # virtual bus module
modinfo can-isotp                     # ISO-TP module (needed from 5.10+)
```

### System packages (Arch Linux)

```bash
sudo pacman -S can-utils python python-pip
```

| Package | Why |
|---|---|
| `can-utils` | `candump`, `cansend`, `cangen` — viewing and sending CAN frames |
| `python` | interpreter (tested on 3.14.8) |
| `python-pip` | installing Python libraries |

On other distributions use the equivalents: `can-utils` via your package manager
(e.g. `apt install can-utils`, `dnf install can-utils`).

### Python packages

```bash
pip install -r requirements.txt
```

| Package | Role |
|---|---|
| `python-can` | SocketCAN access (bus, frames) |
| `can-isotp` | ISO-TP / ISO 15765-2 (segmentation, Flow Control) |
| `udsoncan` | UDS client (ISO 14229) for EOL tests |
| `pytest` | test framework (PASS/FAIL report) |

### Environment verification

```bash
uname -r                 # >= 5.10
python --version         # >= 3.9 (tested 3.14)
candump --version        # from can-utils
sudo modprobe vcan can-isotp && echo "modules OK"
```

## How to use this repo

1. Read `CHEATSHEET.md` — a quick reference of the codes (CAN, ISO-TP, UDS, NRC, DID).
2. The tasks live in the `tasks/` directory. **Do them in order.**
3. Each task file contains: goal, theory, steps, concrete bytes to type,
   a definition of done, and pitfalls.
4. Code is ultimately kept in flat files in the repo root (a deliberate choice:
   fewer files, faster learning). The final structure:

```
eol-can/
├── README.md            # this file
├── CHEATSHEET.md        # code cheat sheet
├── tasks/               # tasks (this guide)
├── setup_vcan.sh        # vcan0 + kernel module init (Stage 0)
├── ecu_sim.py           # UDS server — ECU simulator (Stages 1-8)
├── uds_raw.py           # manual client for sending single requests
├── ecu_nvm.json         # "non-volatile memory" (VIN, DTC) — created at runtime
└── requirements.txt     # python-can, can-isotp, udsoncan, pytest
```

## Project rules

- Diagnostic addresses: the tester sends to `0x7E0`, the ECU responds from `0x7E8`.
- Classic CAN: max 8 bytes per frame. Longer data is cut by ISO-TP.
- Positive UDS response = SID + `0x40`. Negative response = `7F <SID> <NRC>`.

## Stage order

| # | Task | File | Result |
|---|------|------|--------|
| 0 | Environment and `vcan0` | [tasks/00_environment.md](tasks/00_environment.md) | the bus works |
| 1 | CAN frame from Python | [tasks/01_can_frame.md](tasks/01_can_frame.md) | I send/receive raw frames |
| 2 | ISO-TP by hand | [tasks/02_isotp.md](tasks/02_isotp.md) | 17-B VIN as FF/FC/CF |
| 3 | UDS server skeleton | [tasks/03_uds_skeleton.md](tasks/03_uds_skeleton.md) | SID+0x40 and NRC |
| 4 | Sessions and keep-alive | [tasks/04_sessions.md](tasks/04_sessions.md) | `0x10`, `0x3E`, S3 timer |
| 5 | DID: read/write + NVM | [tasks/05_did_nvm.md](tasks/05_did_nvm.md) | `0x22`/`0x2E`, VIN |
| 6 | SecurityAccess | [tasks/06_security.md](tasks/06_security.md) | `0x27` seed & key |

## Development path (after completion)

- Port the ECU logic to STM32 (requires separating UDS logic from transport).
- CAN FD (longer frames, different padding).
- DoIP (UDS over Ethernet/IP — the standard on new platforms).
- Flashing: `0x34` RequestDownload, `0x36` TransferData, `0x37` RequestTransferExit.
- xCP / measurement and calibration.
