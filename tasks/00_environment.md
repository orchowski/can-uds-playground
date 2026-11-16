# Zadanie 0 — Środowisko i magistrala wirtualna (L1/L2)

## Cel

Zrozumieć, że CAN to **broadcast na wspólnej magistrali** — każdy węzeł widzi każdą
ramkę, a nie ma adresowania typu „do kogo". Oraz przygotować `vcan0`.

## Wymagania wstępne

- Arch Linux, dostęp do `sudo`.
- Moduły jądra `vcan` i `can-isotp`.

## Teoria

- `vcan0` to wirtualny interfejs CAN w jądrze — działa jak pętla zwrotna: co wrzucisz,
  to zobaczysz. Ramki wyglądają identycznie jak na prawdziwym `can0`.
- Nie ma arbitrażu ani realnych błędów magistrali, ale format ramek jest ten sam.
- `can-utils` daje narzędzia: `candump` (podgląd), `cansend` (pojedyncza ramka),
  `cangen` (generator ruchu).

## Kroki

1. Doinstaluj narzędzia:
   ```bash
   sudo pacman -S can-utils
   ```
2. Utwórz `setup_vcan.sh`:
   ```bash
   #!/usr/bin/env bash
   set -euo pipefail
   sudo modprobe vcan
   sudo modprobe can-isotp
   sudo ip link add dev vcan0 type vcan 2>/dev/null || true
   sudo ip link set up vcan0
   ip -details link show vcan0
   ```
3. Nadaj prawa wykonania i uruchom:
   ```bash
   chmod +x setup_vcan.sh
   ./setup_vcan.sh
   ```
4. Terminal 1 — podglądaj magistralę:
   ```bash
   candump vcan0
   ```
5. Terminal 2 — wyślij ramkę:
   ```bash
   cansend vcan0 123#DEADBEEF
   ```
6. Sprawdź, że w Terminalu 1 pojawiła się ramka `123 [8] DE AD BE EF ...`.

## Kody / komendy

| Komenda                      | Znaczenie                         |
| ---------------------------- | --------------------------------- |
| `ip link add ... type vcan`  | tworzy wirtualny interfejs CAN    |
| `ip link set up vcan0`       | włącza interfejs                  |
| `candump vcan0`              | wypisuje wszystkie ramki          |
| `cansend vcan0 123#DEADBEEF` | wysyła ramkę ID=`0x123`, dane 4 B |

## Definicja ukończenia

- `setup_vcan.sh` przechodzi bez błędu, `vcan0` jest `UP`.
- Wysłałeś ręcznie ramkę przez `cansend` i zobaczyłeś ją w `candump`.
- Umiesz wyjaśnić: ID ramki, DLC, dane.

## Pułapki

- `ip link add` wymaga uprawnień → dlatego `sudo`.
- Powtórne utworzenie `vcan0` daje błąd „File exists" → dlatego `|| true`.
- `can-isotp` (moduł jądra) jest potrzebny tylko jeśli chcesz użyć surowego
  socketu ISO-TP w jądrze; sam projekt używa `can-isotp` z Pythona, ale
  `modprobe can-isotp` nie zaszkodzi.
