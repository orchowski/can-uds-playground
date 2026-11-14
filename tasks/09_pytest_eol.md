# Zadanie 9 — Automatyczny tester EOL (pytest + udsoncan)

## Cel

Zamienić ręczne `uds_raw.py` w powtarzalny raport PASS/FAIL. To jest „produkt",
który pokażesz na rozmowie.

## Wymagania wstępne

- Ukończone Zadania 0–8.
- `pip install udsoncan can-isotp python-can pytest`.
- Uruchomione w tle: `python ecu_sim.py` (testy zakładają działający ECU i `vcan0`).

## Teoria

- `udsoncan` mapuje NRC na wyjątki/wartości — testy piszesz deklaratywnie.
- `IsoTPSocketConnection` z `udsoncan` używa `can-isotp` (potrafi opakować moduł
  jądra `can-isotp`); alternatywnie `PythonIsoTpConnection` (stack userspace).
- Ponieważ testy dzielą jeden instancji ECU, fixture na starcie robi `0x11 01`
  (hardReset) → default, aby kolejność testów nie miała znaczenia.

## Kroki

1. Nagłówek `test_eol.py` i fixture:
   ```python
   import pytest
   import udsoncan
   from udsoncan.connections import IsoTPSocketConnection
   from udsoncan.client import Client
   from udsoncan import DidCodec
   import isotp

   @pytest.fixture(scope="module")
   def conn():
       c = IsoTPSocketConnection("vcan0", rxid=0x7E8, txid=0x7E0)
       c.open()
       yield c
       c.close()

   @pytest.fixture()
   def client(conn):
       with Client(conn, request_timeout=5) as cli:
           cli.change_session(udsoncan.services.DiagnosticSessionControl.Session.defaultSession)
           yield cli
   ```
2. Testy pozytywne:
   - `test_read_vin_default` — `read_data_by_identifier(0xF190)` w default.
   - `test_session_extended` — `change_session(extendedDiagnosticSession)`.
   - `test_security_unlock` — `request_seed` → HMAC → `send_key`.
   - `test_write_read_vin` — `write_data_by_identifier(0xF190, vin)` + odczyt.
   - `test_read_dtc` / `test_clear_dtc`.
   - `test_routine_start` (uwzględnij `0x78`).
3. Testy negatywne (każdy oczekuje **konkretnego** NRC):
   - zapis VIN w default → `0x7F`,
   - zapis VIN w extended, locked → `0x33`,
   - `27 02` bez seed → `0x24`; zły klucz → `0x35`; 3× → `0x36` (potem `0x37`),
   - nieznany DID → `0x31`, nieznana usługa → `0x11`, zła sub-funkcja → `0x12`,
   - `0x3E 80` → brak odpowiedzi,
   - S3: po >5 s ciszy zapis ponownie odrzucony.
4. Uruchomienie (3 terminale):
   - T1: `python ecu_sim.py`
   - T2: `candump vcan0`
   - T3: `pytest -v test_eol.py`

## Kody / bajty

Spodziewane NRC w testach negatywnych: `7F, 33, 24, 35, 36, 37, 31, 11, 12`.
Warunek PASS = dokładnie ten błąd, nie „jakiś z listy".

## Definicja ukończenia

- `pytest -v test_eol.py` → wszystkie testy PASS.
- Testy negatywne są deterministyczne (konkretny NRC), nie „0x33 lub 0x7F".
- Testy nie zależą od kolejności (dzięki `hardReset` w fixture).

## Pułapki

- `IsoTPSocketConnection` wymaga parametrów `rxid`/`txid` zgodnych z `ecu_sim.py`.
- `request_timeout` musi pokryć przycisk `0x78` (P2*).
- Stan security/attempts resetuj w fixture, inaczej jeden test zatruwa kolejne.
- Nie odpalaj `ecu_sim.py` dwa razy — drugi socket nie dostanie odpowiedzi.
