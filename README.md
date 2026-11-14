# EOL CAN/UDS Simulator — projekt do nauki CAN i UDS

Projekt szkoleniowy: symulator sterownika (ECU) + automatyczny tester produkcyjny
EOL (End Of Line), komunikujące się po wirtualnej magistrali CAN (`vcan0`) z użyciem
ISO-TP (ISO 15765-2) i UDS (ISO 14229).

Cel: nauczyć się **od surowej ramki CAN do raportu PASS/FAIL**, rozumiejąc każdy bajt
i każdy kod błędu. Docelowy kontekst rozmowy: rola testera EOL w Mercedesie.

## Wymagania wstępne (Prerequisites)

Projekt działa wyłącznie na **Linuxie** (potrzebny SocketCAN i `vcan`). Poniżej
konfiguracja zweryfikowana w tym repo.

### System

| Element | Minimum | Testowane tutaj |
|---|---|---|
| System | Linux z SocketCAN | Arch Linux |
| Kernel | **5.10+** (moduł `can-isotp` w drzewie jądra); `vcan` od dawna w drzewie | `7.2.3-arch1-3` |
| Uprawnienia | `sudo`/root — tworzenie `vcan0` i `modprobe` | — |

Moduły jądra sprawdzisz tak:
```bash
uname -r                              # wersja jądra
modinfo vcan                          # moduł magistrali wirtualnej
modinfo can-isotp                     # moduł ISO-TP (potrzebny od 5.10+)
```

### Pakiety systemowe (Arch Linux)

```bash
sudo pacman -S can-utils python python-pip
```

| Pakiet | Po co |
|---|---|
| `can-utils` | `candump`, `cansend`, `cangen` — podgląd i wysyłka ramek CAN |
| `python` | interpreter (testowane na 3.14.8) |
| `python-pip` | instalacja bibliotek z Pythona |

Na innych dystrybucjach odpowiedniki: `can-utils` przez menedżer pakietów
(np. `apt install can-utils`, `dnf install can-utils`).

### Pakiety Python

```bash
pip install -r requirements.txt
```

| Pakiet | Rola |
|---|---|
| `python-can` | dostęp do SocketCAN (magistrala, ramki) |
| `can-isotp` | ISO-TP / ISO 15765-2 (segmentacja, Flow Control) |
| `udsoncan` | klient UDS (ISO 14229) do testów EOL |
| `pytest` | framework testowy (raport PASS/FAIL) |

### Weryfikacja środowiska

```bash
uname -r                 # >= 5.10
python --version         # >= 3.9 (testowane 3.14)
candump --version        # z can-utils
sudo modprobe vcan can-isotp && echo "moduły OK"
```

## Jak korzystać z tego repo

1. Przeczytaj `CHEATSHEET.md` — to ściągawka z kodami (CAN, ISO-TP, UDS, NRC, DID).
2. Zadania są w katalogu `tasks/`. **Rób je po kolei.**
3. Każdy plik zadania zawiera: cel, teorię, kroki, konkretne bajty do wpisania,
   definicję ukończenia i pułapki.
4. Kod docelowo trzymamy w płaskich plikach w katalogu głównym (świadomy wybór:
   mniej plików, szybciej się uczysz). Struktura jaka docelowo powstanie:

```
eol-can/
├── README.md            # ten plik (po Etapie 10 to Twój raport projektu)
├── CHEATSHEET.md        # ściągawka kodów
├── tasks/               # zadania (ten przewodnik)
├── setup_vcan.sh        # inicjalizacja vcan0 + moduły jądra (Etap 0)
├── ecu_sim.py           # serwer UDS — symulator sterownika (Etapy 1-8)
├── uds_raw.py           # ręczny klient do puszczania pojedynczych żądań
├── test_eol.py          # tester EOL w pytest + udsoncan (Etap 9)
├── ecu_nvm.json         # "pamięć nieulotna" (VIN, DTC) — powstaje w runtime
└── requirements.txt     # python-can, can-isotp, udsoncan, pytest
```

## Zasady obowiązujące w projekcie

- Adresy diagnostyczne: tester wysyła na `0x7E0`, ECU odpowiada z `0x7E8`.
- Klasyczny CAN: max 8 bajtów na ramkę. Dłuższe dane tnie ISO-TP.
- Odpowiedź pozytywna UDS = SID + `0x40`. Odpowiedź negatywna = `7F <SID> <NRC>`.
- Testy w `pytest` odpalamy **ręcznie w 3 terminalach** (nie ma auto-startu w fixture):
  - T1: `python ecu_sim.py`
  - T2: `candump vcan0`
  - T3: `pytest -v test_eol.py`

## Kolejność etapów

| # | Zadanie | Plik | Efekt |
|---|---------|------|-------|
| 0 | Środowisko i `vcan0` | [tasks/00_environment.md](tasks/00_environment.md) | magistrala działa |
| 1 | Ramka CAN z Pythona | [tasks/01_can_frame.md](tasks/01_can_frame.md) | nadaję/odbijam surowe ramki |
| 2 | ISO-TP ręcznie | [tasks/02_isotp.md](tasks/02_isotp.md) | 17-B VIN jako FF/FC/CF |
| 3 | Szkielet serwera UDS | [tasks/03_uds_skeleton.md](tasks/03_uds_skeleton.md) | SID+0x40 i NRC |
| 4 | Sesje i keep-alive | [tasks/04_sessions.md](tasks/04_sessions.md) | `0x10`, `0x3E`, timer S3 |
| 5 | DID: odczyt/zapis + NVM | [tasks/05_did_nvm.md](tasks/05_did_nvm.md) | `0x22`/`0x2E`, VIN |
| 6 | SecurityAccess | [tasks/06_security.md](tasks/06_security.md) | `0x27` seed & key |
| 7 | DTC | [tasks/07_dtc.md](tasks/07_dtc.md) | `0x19`/`0x14` |
| 8 | RoutineControl + `0x78` | [tasks/08_routine.md](tasks/08_routine.md) | `0x31` + responsePending |
| 9 | Tester EOL (pytest) | [tasks/09_pytest_eol.md](tasks/09_pytest_eol.md) | raport PASS/FAIL |
| 10 | Dokumentacja + log | [tasks/10_readme_docs.md](tasks/10_readme_docs.md) | README z adnotowanym candump |

## Ścieżka rozwoju (po ukończeniu)

- Port logiki sterownika na STM32 (wymaga rozdzielenia logiki UDS od transportu).
- CAN FD (dłuższe ramki, inne wypełnienie).
- DoIP (UDS po Ethernet/IP — standard nowych platform).
- Flashowanie: `0x34` RequestDownload, `0x36` TransferData, `0x37` RequestTransferExit.
- xCP / pomiar i kalibracja.
