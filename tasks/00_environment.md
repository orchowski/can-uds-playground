# Task 0 — Environment and virtual bus (L1/L2)

## Goal

Understand that CAN is a **broadcast on a shared bus** — every node sees every
frame, and there is no "to whom" kind of addressing. Also set up `vcan0`.

## Prerequisites

- Arch Linux, `sudo` access.
- Kernel modules `vcan` and `can-isotp`.

## Theory

- `vcan0` is a virtual CAN interface in the kernel — it behaves like a loopback:
  whatever you put in, you see. Frames look identical to a real `can0`.
- There is no arbitration or real bus errors, but the frame format is the same.
- `can-utils` provides the tools: `candump` (view), `cansend` (single frame),
  `cangen` (traffic generator).

## Steps

1. Install the tools:
   ```bash
   sudo pacman -S can-utils
   ```
2. Create `setup_vcan.sh`:
   ```bash
   #!/usr/bin/env bash
   set -euo pipefail
   sudo modprobe vcan
   sudo modprobe can-isotp
   sudo ip link add dev vcan0 type vcan 2>/dev/null || true
   sudo ip link set up vcan0
   ip -details link show vcan0
   ```
3. Make it executable and run it:
   ```bash
   chmod +x setup_vcan.sh
   ./setup_vcan.sh
   ```
4. Terminal 1 — watch the bus:
   ```bash
   candump vcan0
   ```
5. Terminal 2 — send a frame:
   ```bash
   cansend vcan0 123#DEADBEEF
   ```
6. Check that a frame `123 [8] DE AD BE EF ...` appeared in Terminal 1.

## Codes / commands

| Command                      | Meaning                           |
| ---------------------------- | --------------------------------- |
| `ip link add ... type vcan`  | creates a virtual CAN interface   |
| `ip link set up vcan0`       | brings the interface up           |
| `candump vcan0`              | prints all frames                 |
| `cansend vcan0 123#DEADBEEF` | sends a frame ID=`0x123`, data 4 B |

## Definition of done

- `setup_vcan.sh` runs without error and `vcan0` is `UP`.
- You sent a frame manually with `cansend` and saw it in `candump`.
- You can explain: frame ID, DLC, data.

## Pitfalls

- `ip link add` needs privileges → hence `sudo`.
- Creating `vcan0` again gives a "File exists" error → hence `|| true`.
- `can-isotp` (kernel module) is only needed if you want to use the raw kernel
  ISO-TP socket; the project itself uses `can-isotp` from Python, but
  `modprobe can-isotp` does no harm.
