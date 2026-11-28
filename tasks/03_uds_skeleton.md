# Zadanie 3 — Szkielet serwera UDS + negatywne odpowiedzi (L7)

## Cel

Zbudować dyspozytor UDS: rozpoznaje SID, woła handler, zwraca SID+0x40 albo
`7F <SID> <NRC>`. Zrozumieć standardową formę każdej wymiany.

## Wymagania wstępne

- Ukończone Zadanie 2 (masz `recv_isotp`/`send_isotp` w `ecu_sim.py`).

## Teoria

- Żądanie: `<SID> [<subfunction>] [<dane>]`.
- Pozytywna odpowiedź: `<SID+0x40> [...]`.
- Negatywna: `7F <SID> <NRC>`.
- Nieznany SID → `0x11` serviceNotSupported.
- Znany SID, zła długość → `0x13` incorrectMessageLengthOrInvalidFormat.
- „Pusta" usługa do testu: `0x3E` TesterPresent (`3E 00` → `7E 00`).

## Kroki

1. W `ecu_sim.py` dodaj strukturę dyspozytora:
   ```python
   HANDLERS = {}

   def handler(sid):
       def deco(fn):
           HANDLERS[sid] = fn
           return fn
       return deco

   @handler(0x3E)
   def tester_present(req):
       return bytes([0x7E, req[1]])   # echo subfunkcji
   ```
2. Dodaj pętlę obsługi:
   ```python
   def handle(req: bytes) -> bytes:
       if not req:
           return None
       sid = req[0]
       fn = HANDLERS.get(sid)
       if fn is None:
           return bytes([0x7F, sid, 0x11])      # serviceNotSupported
       try:
           return fn(req)
       except UdsError as e:
           return bytes([0x7F, sid, e.nrc])
   ```
3. Zdefiniuj wyjątek i helper NRC:
   ```python
   class UdsError(Exception):
       def __init__(self, nrc): self.nrc = nrc
   ```
4. W `uds_raw.py`: wyślij `3E00` → oczekuj `7E 00`; wyślij `1003` (jeszcze nieobsłużone)
   → oczekuj `7F 10 11`.

## Kody / bajty

| Żądanie | Odpowiedź  | Znaczenie                      |
| ------- | ---------- | ------------------------------ |
| `3E 00` | `7E 00`    | TesterPresent OK               |
| `10 03` | `7F 10 11` | (na razie) usługa nieobsłużona |
| `99`    | `7F 99 11` | nieznana usługa                |

## Definicja ukończenia

- Dyspozytor działa: znane SID-y wołają handler, nieznane dostają `7F .. 11`.
- `0x3E 00` zwraca `7E 00`.

## Pułapki

- Trzymaj NRC jako stałe (np. `NRC_SNS = 0x11`), nie magiczne liczby w kodzie.
- Uważaj na `0x7F`: to i SID negatywnej odpowiedzi, i NRC `0x7F`
  (serviceNotSupportedInActiveSession) — nie pomyl kontekstu.
