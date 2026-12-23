# Task 1 — CAN frame from Python (L2)

## Goal

Master `python-can`: sending and receiving **raw** frames without UDS and without
ISO-TP. Understand that under all of UDS are ordinary CAN frames.

## Prerequisites

- Task 0 completed (`vcan0` works).
- `pip install python-can`.

## Theory

- `python-can` provides `Bus` (bus) and `Message` (frame).
- `Message` has: `arbitration_id` (ID), `data` (bytes), `dlc`, `is_extended_id`.
- In this project: the tester sends to `0x7E0`, the ECU responds on `0x7E8`.
  Two different IDs are the only way to tell the direction apart — a CAN frame has
  no separate "source address" field.
- Setting `receive_own_messages=False` (default) means you don't receive what you
  sent yourself.

## Steps

1. Create `uds_raw.py` — minimal for now:
   ```python
   import can, sys

   TX = 0x7E0
   RX = 0x7E8

   def main():
       payload = bytes.fromhex(sys.argv[1])   # e.g. "1003"
       bus = can.Bus(interface="socketcan", channel="vcan0")
       bus.send(can.Message(arbitration_id=TX, data=payload, is_extended_id=False))
       print(f"TX 7E0# {payload.hex()}")
       for msg in bus:                        # wait for the response
           if msg.arbitration_id == RX:
               print(f"RX {msg.arbitration_id:03X}# {msg.data.hex()}")
               break
       bus.shutdown()

   if __name__ == "__main__":
       main()
   ```
2. Create `ecu_sim.py` — listen only for now:
   ```python
   import can

   bus = can.Bus(interface="socketcan", channel="vcan0")
   print("ECU listening on 0x7E0...")
   for msg in bus:
       if msg.arbitration_id == 0x7E0:
           print(f"RX {msg.arbitration_id:03X}# {msg.data.hex()}")
   ```
3. Terminal 1: `python ecu_sim.py`, Terminal 2: `candump vcan0`,
   Terminal 3: `python uds_raw.py 1003`.

## Codes / bytes

| Element | Value |
|---|---|
| Tester ID | `0x7E0` |
| ECU ID | `0x7E8` |
| Example data | `10 03` (not yet UDS — the ECU sends nothing back) |

## Definition of done

- `uds_raw.py 1003` sends a frame; you see it in `candump` and in the `ecu_sim.py` log.
- You can explain why we send to `0x7E0` and listen on `0x7E8`.

## Pitfalls

- Without `is_extended_id=False`, python-can may treat the ID as extended.
- Use `bus.recv(timeout=...)` instead of a `for` loop — otherwise your test may hang.
- Run `ecu_sim.py` with the canonical `python`, not `python3` (your choice, but be consistent).
