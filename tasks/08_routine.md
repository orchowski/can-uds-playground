# Zadanie 8 — RoutineControl (0x31) + ResponsePending (0x78)

## Cel

Poznać długo trwające operacje i **NRC 0x78 ResponsePending** — klasyczny temat
na rozmowie kwalifikacyjnej. Nauczyć klienta czekać na finalną odpowiedź.

## Wymagania wstępne

- Ukończone Zadanie 4 (sesje) i Zadanie 3 (dyspozytor).

## Teoria

- `0x31 RoutineControl` sub-funkcje: `01` start, `02` stop, `03` requestResults.
- Żądanie: `31 <sub> <routineId hi> <lo> [dane]`.
- Gdy routyna trwa dłużej niż P2 (50 ms), ECU wysyła najpierw
  `7F 31 78` (responsePending), a po zakończeniu finalną odpowiedź `71 ...`.
- Tester musi czekać na finalną odpowiedź w oknie P2* (tu 5000 ms), a nie uznać
  `0x78` za błąd.
- Nieznana rutyna → `0x31`; zła sub-funkcja → `0x12`.

## Kroki

1. Zdefiniuj rutynę (id `FF 01` = „EOL self check"):
   ```python
   ROUTINE_ID = b"\xff\x01"

   @handler(0x31)
   def routine_control(req):
       sub = req[1]
       rid = req[2:4]
       if sub not in (0x01, 0x02, 0x03):
           raise UdsError(0x12)
       if rid != ROUTINE_ID:
           raise UdsError(0x31)
       if sub == 0x01:
           return run_eol_routine()
       return bytes([0x71, sub]) + rid + b"\x00"
   ```
2. Emuluj długą operację z responsePending:
   ```python
   def run_eol_routine():
       send(ecu, bytes([0x7F, 0x31, 0x78]))   # responsePending
       time.sleep(1.0)                        # symulacja liczenia
       send(ecu, bytes([0x71, 0x01]) + ROUTINE_ID + b"\x00")  # wynik OK
       return None                            # odpowiedź już wysłana
   ```
3. W `uds_raw.py` dodaj obsługę `0x78`: po jego odebraniu czekaj dalej
   (max do P2*) na kolejną odpowiedź.

## Kody / bajty

| Żądanie | Odpowiedź | Warunek |
|---|---|---|
| `31 01 FF 01` | `7F 31 78` → `71 01 FF 01 00` | start rutyny |
| `31 02 FF 01` | `71 02 FF 01 00` | stop |
| `31 03 FF 01` | `71 03 FF 01 00` | wyniki |
| `31 01 12 34` | `7F 31 31` | nieznana rutyna |
| `31 09 FF 01` | `7F 31 12` | zła sub-funkcja |

## Definicja ukończenia

- W `candump` widać parę `7F 31 78` … `71 01 FF 01 00`.
- Klient nie przerywa po `0x78`, tylko czeka na finalną odpowiedź.
- Nieznana rutyna/sub-funkcja zwraca właściwe NRC.

## Pułapki

- Nie uznawaj `0x78` za błąd — to „czekaj".
- Timeout klienta musi być ≥ P2*; w przeciwnym razie zerwie połączenie mimo pracy ECU.
- `0x78` można wysłać wielokrotnie — test odporności klienta.
