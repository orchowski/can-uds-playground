# Zadanie 5 — DID: odczyt i zapis (0x22 / 0x2E) + NVM

## Cel

Zrozumieć adresowanie danych przez DID-y, wielokrotny odczyt oraz reguły dostępu
do zapisu. Dodać „pamięć nieulotną" (emulacja EEPROM/flash).

## Wymagania wstępne

- Ukończone Zadanie 4 (sesje i blokada działają).

## Teoria

- DID = 2 bajty. `0x22` może odczytać **wiele** DID-ów w jednym żądaniu.
- `0x2E` zapisuje jeden DID; ochrona zapisu oparta o sesję i security.
- VIN (`F190`, 17 B ASCII) wymaga extended + odblokowania (chroni przed
  nieautoryzowaną zmianą numeru nadwozia).
- Nieznany DID przy `0x22`/`0x2E` → `0x31` requestOutOfRange.
- Zła długość przy `0x2E` → `0x13`.

## Kroki

1. Zdefiniuj tabelę DID-ów:
   ```python
   DIDS = {
       0xF186: ("session",    1),
       0xF187: ("supplier",   None),   # ASCII
       0xF191: ("sw_version", None),   # ASCII
       0xF190: ("vin",        17),
   }
   ```
2. NVM w `ecu_nvm.json`:
   ```python
   def load_nvm():
       try:
           return json.load(open("ecu_nvm.json"))
       except FileNotFoundError:
           return {"vin": "WDB00000000000000"}
   ```
3. Zaimplementuj `0x22`:
   ```python
   @handler(0x22)
   def read_did(req):
       out = bytearray([0x62])
       for i in range(1, len(req), 2):
           did = int.from_bytes(req[i:i+2], "big")
           if did not in DIDS:
               raise UdsError(0x31)
           out += did.to_bytes(2, "big") + draft_value(did)
       return bytes(out)
   ```
4. Zaimplementuj `0x2E` z kontrolą dostępu:
   ```python
   @handler(0x2E)
   def write_did(req):
       did = int.from_bytes(req[1:3], "big")
       val = req[3:]
       if did not in DIDS:
           raise UdsError(0x31)
       if did == 0xF190:
           if ecu.session != 0x03:
               raise UdsError(0x7F)      # serviceNotSupportedInActiveSession
           if not ecu.unlocked:
               raise UdsError(0x33)      # securityAccessDenied
           if len(val) != 17:
               raise UdsError(0x13)
           ecu.nvm["vin"] = val.decode("ascii")
           save_nvm(ecu.nvm)
       return bytes([0x6E]) + did.to_bytes(2, "big")
   ```

## Kody / bajty

| Żądanie                          | Odpowiedź                   | Warunek       |
| -------------------------------- | --------------------------- | ------------- |
| `22 F1 90`                       | `62 F1 90 <17B>`            | zawsze        |
| `22 F1 86 F1 90`                 | `62 F1 86 <1B> F1 90 <17B>` | multi-DID     |
| `22 12 34`                       | `7F 22 31`                  | nieznany DID  |
| `2E F1 90 <17B>` (default)       | `7F 2E 7F`                  | zła sesja     |
| `2E F1 90 <17B>` (ext, locked)   | `7F 2E 33`                  | brak security |
| `2E F1 90 <zła dł.>`             | `7F 2E 13`                  | zła długość   |
| `2E F1 90 <17B>` (ext, unlocked) | `6E F1 90`                  | OK            |

## Definicja ukończenia

- Odczyt VIN działa w każdej sesji.
- Zapis przechodzi tylko w extended + unlocked, inaczej właściwe NRC.
- Po restarcie `ecu_sim.py` VIN przetrwał (plik `ecu_nvm.json`).

## Pułapki

- Kolejność sprawdzeń ma znaczenie: nieznany DID → `0x31` **przed** kontrolą sesji.
- Big-endian dla DID (`F1 90`, nie `90 F1`).
- Multi-DID: poprawnie przesuwaj indeks o 2 bajty na DID.
