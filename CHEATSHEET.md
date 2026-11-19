# CHEATSHEET — CAN / ISO-TP / UDS

Ściągawka na cały projekt. Trzymaj otwartą obok `tasks/`.

---

## 1. Warstwy

| Warstwa | Standard             | Co robi                                               |
| ------- | -------------------- | ----------------------------------------------------- |
| L1/L2   | CAN 2.0              | magistrala, ramki, arbitraż, max 8 B danych           |
| L3/L4   | ISO 15765-2 (ISO-TP) | segmentacja >8 B, kontrolą przepływu (Flow Control)   |
| L7      | ISO 14229 (UDS)      | usługi diagnostyczne (sesje, odczyt/zapis, security…) |

---

## 2. Ramka CAN

Format can-utils: `ID#DATA` (hex), np. `7E0#1003`.

- `7E0` = standard arbitration ID (11 bit).
- `1003` = 2 bajty danych: `10`, `03`.
- DLC (Data Length Code) = liczba bajtów danych.
- Klasyczny CAN: 0–8 B. Pad do 8 B przez dopisanie `00`, np. `7E0#1003000000000000`.

Adresy w tym projekcie:

| Kierunek                 | CAN ID  |
| ------------------------ | ------- |
| tester → ECU (żądanie)   | `0x7E0` |
| ECU → tester (odpowiedź) | `0x7E8` |

---

## 3. ISO-TP — bajt PCI (Protocol Control Information)

Bajt 0 (nazywany PCI) koduje typ ramki w górnym nibble:

| Typ                    | Bajt 0 | Układ          | Znaczenie                                               |
| ---------------------- | ------ | -------------- | ------------------------------------------------------- |
| Single Frame (SF)      | `0x0L` | `0L d1..dL`    | L = długość (1–7)                                       |
| First Frame (FF)       | `0x1H` | `1H L1 d1..d6` | H = starszy nibble długości, L1 = młodszy bajt długości |
| Consecutive Frame (CF) | `0x2N` | `2N d1..d7`    | N = sequence number (0–15, zawija)                      |
| Flow Control (FC)      | `0x3F` | `3F BS STmin`  | F = status, BS = BlockSize, STmin = separation time     |

**Statusy FC (F):** `0` = CTS (Continue To Send), `1` = WT (Wait), `2` = OVFLW (overflow).

**Przykład: 17-bajtowy payload**

Payload: `WDB123456789012345` (17 znaków ASCII).

1. FF: `10 11` + pierwsze 6 B → `10 11 57 44 42 31 32 33` (`57`=`W`, `44`=`D`, `42`=`B`, `31`=`1`, `32`=`2`, `33`=`3`)
2. FC od odbiorcy: `30 00 00` (CTS, bez bloków, STmin=0)
3. CF1: `21` + kolejne 7 B → `21 34 35 36 37 38 39 30`
4. CF2: `22` + ostatnie 4 B + pad → `22 31 32 33 34 00 00 00`

Liczba CF = ceil((długość − 6) / 7) = ceil(11 / 7) = 2.

Zasady:

- Sequence number w CF startuje od `1` po FF i rośnie mod 16 (…14, 15, 0, 1…).
- Pad po ostatnim bajcie do 8 B (tu `00`).
- BS = 0 → nadawca nie czeka na kolejne FC. STmin = 0 → brak wymuszonej przerwy.

---

## 4. UDS — SID-y usług

| SID    | Usługa                     | Sub-funkcje                                                        |
| ------ | -------------------------- | ------------------------------------------------------------------ |
| `0x10` | DiagnosticSessionControl   | `01` default, `02` programming, `03` extended                      |
| `0x11` | ECUReset                   | `01` hardReset, `02` keyOffOnReset, `03` softReset                 |
| `0x14` | ClearDiagnosticInformation | — (3-B groupOfDTC)                                                 |
| `0x19` | ReadDTCInformation         | `01` countByMask, `02` byStatusMask, `04` snapshot, `0A` supported |
| `0x22` | ReadDataByIdentifier       | — (DID-y)                                                          |
| `0x27` | SecurityAccess             | `01` requestSeed, `02` sendKey                                     |
| `0x2E` | WriteDataByIdentifier      | — (DID + dane)                                                     |
| `0x31` | RoutineControl             | `01` start, `02` stop, `03` requestResults                         |
| `0x3E` | TesterPresent              | `00` (bit `0x80` = suppress)                                       |
| `0x7F` | NegativeResponse           | — (SID + NRC)                                                      |

Odpowiedź pozytywna = SID + `0x40`:
`0x10`→`0x50`, `0x11`→`0x51`, `0x14`→`0x54`, `0x19`→`0x59`,
`0x22`→`0x62`, `0x27`→`0x67`, `0x2E`→`0x6E`, `0x31`→`0x71`, `0x3E`→`0x7E`.

Odpowiedź negatywna: `7F <SID> <NRC>`, np. `7F 2E 33`.

---

## 5. NRC — Negative Response Codes

| NRC    | Nazwa                                    | Kiedy                            |
| ------ | ---------------------------------------- | -------------------------------- |
| `0x10` | generalReject                            | ogólne odrzucenie                |
| `0x11` | serviceNotSupported                      | nieznana usługa                  |
| `0x12` | subFunctionNotSupported                  | usługa znana, zła sub-funkcja    |
| `0x13` | incorrectMessageLengthOrInvalidFormat    | zła długość żądania              |
| `0x14` | responseTooLong                          | odpowiedź za długa               |
| `0x21` | busyRepeatRequest                        | zajęty                           |
| `0x22` | conditionsNotCorrect                     | warunki nie spełnione            |
| `0x24` | requestSequenceError                     | zła kolejność (np. key bez seed) |
| `0x31` | requestOutOfRange                        | nieznany DID / rutyna / zakres   |
| `0x33` | securityAccessDenied                     | wymagane odblokowanie            |
| `0x35` | invalidKey                               | zły klucz                        |
| `0x36` | exceededNumberOfAttempts                 | przekroczono liczbę prób         |
| `0x37` | requiredTimeDelayNotExpired              | trwa blokada czasowa             |
| `0x70` | uploadDownloadNotAccepted                | flash niedozwolony               |
| `0x78` | requestCorrectlyReceived-ResponsePending | „czekaj, liczę"                  |
| `0x7E` | subFunctionNotSupportedInActiveSession   | zła sub-funkcja w tej sesji      |
| `0x7F` | serviceNotSupportedInActiveSession       | usługa zła w tej sesji           |

Wybrane w projekcie: `11, 12, 13, 22, 24, 31, 33, 35, 36, 37, 78, 7F`.

---

## 6. DID — Data Identifiers

| DID    | Znaczenie                                         | Rozmiar    |
| ------ | ------------------------------------------------- | ---------- |
| `F186` | ActiveDiagnosticSession                           | 1 B        |
| `F187` | VehicleManufacturerSparePartNumber                | ASCII      |
| `F191` | VehicleManufacturerECUHardwareNumber / SW version | ASCII      |
| `F190` | VIN (VehicleIdentificationNumber)                 | 17 B ASCII |

DID to 2 bajty. `0x2E F1 90 <dane>` zapisuje, `0x22 F1 90` czyta.

---

## 7. Timery UDS

| Timer     | Znaczenie                          | Wartość w projekcie |
| --------- | ---------------------------------- | ------------------- |
| P2server  | max czas odpowiedzi ECU            | 50 ms (`00 32`)     |
| P2*server | max czas po `0x78`                 | 5000 ms (`01 F4`)   |
| S3server  | brak aktywności → reset do default | 5000 ms             |

P2/P2* ECU zwraca w pozytywnej odpowiedzi na `0x10`:
`50 <sub> 00 32 01 F4`.

---

## 8. DTC — status byte (bity)

| Bit | Nazwa                              |
| --- | ---------------------------------- |
| 0   | testFailed                         |
| 1   | testFailedThisOperationCycle       |
| 2   | pendingDTC                         |
| 3   | confirmedDTC                       |
| 4   | testNotCompletedSinceLastClear     |
| 5   | testFailedSinceLastClear           |
| 6   | testNotCompletedThisOperationCycle |
| 7   | warningIndicatorRequested          |

Przykład: status `0x09` = `0000 1001` = testFailed (bit0) + confirmedDTC (bit3).

Format rekordu DTC (reportDTCByStatusMask): 3 B kodu (High/Mid/Low) + 1 B statusu.

Przykładowe kody: `U0100` (0xC0? — tu uproszczone `C0 10 00`? w praktyce 3 B), `B1234`.
W projekcie trzymamy kody jako 3 bajty hex, np. `C0 10 00` dla `U0100`.

---

## 9. Sekwencja commissioning EOL (przykład)

```
10 03                    -> 50 03 00 32 01 F4     # sesja extended
27 01                    -> 67 01 <8B seed>        # żądanie seed
27 02 <8B key>           -> 67 02                  # klucz = HMAC-SHA256(secret, seed)[:8]
2E F1 90 <17B VIN>       -> 6E F1 90               # zapis VIN
22 F1 90                 -> 62 F1 90 <17B VIN>     # odczyt kontrolny
19 02 FF                 -> 59 02 FF <n> <DTC...>  # odczyt DTC
14 FF FF FF              -> 54                     # skasowanie DTC
31 01 FF 01              -> 7F 31 78 (pending) ... 71 01 FF 01 00  # rutyna
```
