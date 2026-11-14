# Zadanie 7 — Pamięć błędów: DTC (0x19 / 0x14)

## Cel

Zrozumieć, że EOL zawsze **czyta i kasuje** DTC przed wydaniem auta, oraz poznać
format bajtu statusu DTC.

## Wymagania wstępne

- Ukończone Zadanie 5 (NVM działa).

## Teoria

- `0x19 ReadDTCInformation` sub-funkcje:
  - `01` reportNumberOfDTCByStatusMask → liczba DTC pasujących do maski,
  - `02` reportDTCByStatusMask → lista DTC (3 B kodu + 1 B statusu),
  - `0A` reportSupportedDTC.
- Maskę i groupOfDTC podajemy jako bajty (maski `FF` = wszystkie).
- `0x14 ClearDiagnosticInformation`: 3-bajtowy groupOfDTC (`FFFFFF` = wszystkie).
- Bajt statusu: bit0 testFailed, bit3 confirmedDTC (patrz CHEATSHEET sekcja 8).

## Kroki

1. Zainicjuj DTC w NVM (kod zawsze 3 bajty hex):
   ```python
   DEFAULT_DTCS = [
       {"code": bytes.fromhex("C01000"), "status": 0x09},  # U0100
       {"code": bytes.fromhex("B12340"), "status": 0x09},  # B1234 (uproszczone)
   ]
   ```
2. `0x19 01` — liczba:
   ```python
   @handler(0x19)
   def read_dtc(req):
       sub = req[1]
       mask = req[2]
       if sub == 0x01:
           count = sum(1 for d in dtcs if d["status"] & mask)
           return bytes([0x59, 0x01, mask, 0x01 if dtcs else 0x00]) + \
                  count.to_bytes(2, "big")          # availabilityMask + formatId + count
       if sub == 0x02:
           out = bytearray([0x59, 0x02, mask])
           for d in dtcs:
               if d["status"] & mask:
                   out += d["code"] + bytes([d["status"]])
           return bytes(out)
       raise UdsError(0x12)
   ```
3. `0x14` — kasowanie:
   ```python
   @handler(0x14)
   def clear_dtc(req):
       if req[1:4] in (b"\xff\xff\xff",):
           dtcs.clear()
           save_nvm()
           return bytes([0x54])
       raise UdsError(0x31)
   ```

## Kody / bajty

| Żądanie | Odpowiedź | Znaczenie |
|---|---|---|
| `19 01 FF` | `59 01 FF <avMask> <fmt> <count hi lo>` | liczba DTC |
| `19 02 FF` | `59 02 FF <3B code><status> ...` | lista DTC |
| `14 FF FF FF` | `54` | skasuj wszystko |

Przykład rekordu: `C0 10 00 09` = kod `U0100`, status `0x09` (testFailed + confirmedDTC).

## Definicja ukończenia

- `19 01 FF` zwraca liczbę DTC; `19 02 FF` zwraca rekordy z kodem i statusem.
- `14 FF FF FF` kasuje, kolejne `19 01 FF` zwraca count = 0.
- DTC przetrwały restart ECU.

## Pułapki

- Format `59 01` bywa myląco długi (availabilityMask + DTCFormatIdentifier + count).
  Trzymaj się jednej spójnej konwencji i opisz ją w README.
- Maska statusu filtruje DTC bit po bicie — `FF` = wszystkie.
- Po skasowaniu nie zostawiaj pustej listy w NVM w stanie „None".
