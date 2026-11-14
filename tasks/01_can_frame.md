# Zadanie 1 — Ramka CAN z Pythona (L2)

## Cel

Opanować `python-can`: wysyłanie i odbiór **surowych** ramek bez UDS i bez ISO-TP.
Zrozumieć, że pod całym UDS-em są zwykłe ramki CAN.

## Wymagania wstępne

- Ukończone Zadanie 0 (`vcan0` działa).
- `pip install python-can`.

## Teoria

- `python-can` udostępnia `Bus` (magistrala) i `Message` (ramka).
- `Message` ma: `arbitration_id` (ID), `data` (bajty), `dlc`, `is_extended_id`.
- W tym projekcie: tester wysyła na `0x7E0`, ECU odpowiada na `0x7E8`.
  Dwa różne ID to jedyny sposób rozróżnienia kierunku — ramka CAN nie ma osobnego
  pola „adres źródłowy".
- Ustawienie `receive_own_messages=False` (domyślne) oznacza, że nie odbierasz tego,
  co sam wysłałeś.

## Kroki

1. Utwórz `uds_raw.py` — na razie minimalny:
   ```python
   import can, sys

   TX = 0x7E0
   RX = 0x7E8

   def main():
       payload = bytes.fromhex(sys.argv[1])   # np. "1003"
       bus = can.Bus(interface="socketcan", channel="vcan0")
       bus.send(can.Message(arbitration_id=TX, data=payload, is_extended_id=False))
       print(f"TX 7E0# {payload.hex()}")
       for msg in bus:                        # czekaj na odpowiedź
           if msg.arbitration_id == RX:
               print(f"RX {msg.arbitration_id:03X}# {msg.data.hex()}")
               break
       bus.shutdown()

   if __name__ == "__main__":
       main()
   ```
2. Utwórz `ecu_sim.py` — na razie tylko nasłuch:
   ```python
   import can

   bus = can.Bus(interface="socketcan", channel="vcan0")
   print("ECU nasłuchuje na 0x7E0...")
   for msg in bus:
       if msg.arbitration_id == 0x7E0:
           print(f"RX {msg.arbitration_id:03X}# {msg.data.hex()}")
   ```
3. Terminal 1: `python ecu_sim.py`, Terminal 2: `candump vcan0`,
   Terminal 3: `python uds_raw.py 1003`.

## Kody / bajty

| Element | Wartość |
|---|---|
| ID testera | `0x7E0` |
| ID ECU | `0x7E8` |
| Przykład danych | `10 03` (to jeszcze nie UDS — ECU nic nie odsyła) |

## Definicja ukończenia

- `uds_raw.py 1003` wysyła ramkę, widać ją w `candump` i w logu `ecu_sim.py`.
- Umiesz wyjaśnić, dlaczego nadajemy pod `0x7E0`, a nasłuchujemy `0x7E8`.

## Pułapki

- Bez `is_extended_id=False` python-can może potraktować ID jako rozszerzone.
- `bus.recv(timeout=...)` zamiast pętli `for` — inaczej możesz zawiesić test.
- Uruchamiasz `ecu_sim.py` z kanonicznym `python`, nie `python3` (jak wolisz, ale konsekwentnie).
