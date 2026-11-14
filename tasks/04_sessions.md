# Zadanie 4 — Sesje i keep-alive (0x10, 0x3E, timer S3)

## Cel

Zrozumieć, że **uprawnienia i „życie" sesji steruje ECU**, a tester musi podtrzymywać
sesję. Poznać suppressPosRspMsgIndicationBit.

## Wymagania wstępne

- Ukończone Zadanie 3.

## Teoria

- `0x10 DiagnosticSessionControl` przełącza sesję:
  - `01` default, `02` programming, `03` extended.
- Odpowiedź pozytywna zawiera czasy P2 i P2*:
  `50 <sub> <P2 hi> <P2 lo> <P2* hi> <P2* lo>` = `50 03 00 32 01 F4`,
  gdzie P2 = 0x0032 = 50 ms, P2* = 0x01F4 = 5000 ms.
- **Timer S3server** (5000 ms): brak aktywności → automatyczny powrót do sesji
  domyślnej i ponowne zablokowanie security.
- `0x3E TesterPresent`: `00`; bit `0x80` (`3E 80`) = **suppressPosRsp** → brak
  odpowiedzi, ale timer i tak się resetuje.
- Wymiana niepasująca do sesji → `0x7F <SID> 0x7F` (serviceNotSupportedInActiveSession).

## Kroki

1. Dodaj stan ECU:
   ```python
   class Ecu:
       def __init__(self):
           self.session = 0x01
           self.unlocked = False
           self.last_activity = time.monotonic()
   ```
2. Zaimplementuj `0x10`:
   ```python
   @handler(0x10)
   def session_control(req):
       sub = req[1]
       if sub not in (0x01, 0x02, 0x03):
           raise UdsError(0x12)                       # subFunctionNotSupported
       ecu.session = sub
       if sub == 0x01:                                 # powrót do default
           ecu.unlocked = False
       return bytes([0x50, sub, 0x00, 0x32, 0x01, 0xF4])
   ```
3. `0x3E` z obsługą suppress:
   ```python
   @handler(0x3E)
   def tester_present(req):
       sub = req[1]
       reset_s3()
       if sub & 0x80:
           return None                                 # brak odpowiedzi
       return bytes([0x7E, sub & 0x7F])
   ```
4. W pętli głównej pilnuj timera S3 (sprawdzaj co ~100 ms):
   ```python
   if time.monotonic() - ecu.last_activity > 5.0:
       ecu.session = 0x01
       ecu.unlocked = False
   ```
5. Resetuj `last_activity` w `handle()` dla każdego poprawnego żądania.

## Kody / bajty

| Żądanie | Odpowiedź |
|---|---|
| `10 01` | `50 01 00 32 01 F4` |
| `10 03` | `50 03 00 32 01 F4` |
| `10 07` | `7F 10 12` |
| `3E 00` | `7E 00` |
| `3E 80` | (brak odpowiedzi) |

## Definicja ukończenia

- Przejście `10 01` ↔ `10 03` działa; `10 07` → `7F 10 12`.
- Po >5 s ciszy ECU wraca do default (widać w logu serwera).
- `3E 80` nie generuje odpowiedzi, ale resetuje timer.

## Pułapki

- Uśpienie (sleep) w głównej pętli blokuje recv — użyj `recv(timeout=0.1)` w pętli.
- Nie zapomnij zablokować `security` przy powrocie do sesji domyślnej.
- P2/P2* to deklaracja ECU; tester ustawia własne timeouty na ich podstawie.
