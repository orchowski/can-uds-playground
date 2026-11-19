# Zadanie 2 — ISO-TP własnymi rękami (L3/L4) — najważniejsze

## Cel

Zrozumieć segmentację ISO-TP (ISO 15765-2), budując **ręcznie** ramki dla payloadu
większego niż 8 bajtów. Bez tego etapu UDS to magia.

## Wymagania wstępne

- Ukończone Zadanie 1.
- `pip install can-isotp` (przyda się w kroku 6).

## Teoria

Zobacz `CHEATSHEET.md` sekcja 3. Skrót: bajt 0 (PCI) niesie typ ramki w górnym nibble.

| Typ | PCI    | Opis                                                   |
| --- | ------ | ------------------------------------------------------ |
| SF  | `0x0L` | dane ≤ 7 B, L = długość                                |
| FF  | `0x1H` | początek długiego komunikatu, H+L1 = 12-bitowa długość |
| CF  | `0x2N` | kontynuacja, N = numer sekwencji                       |
| FC  | `0x3F` | kontrola przepływu (status, BlockSize, STmin)          |

## Kroki

1. Zdefiniuj payload (17 B VIN): `WDB123456789012345` → ASCII:
   ```
   57 44 42 31 32 33 34 35 36 37 38 39 30 31 32 33 34 35
   ```
2. Zbuduj **First Frame** `0x10 0x11` + pierwsze 6 B:
   ```
   10 11 57 44 42 31 32 33
   ```
   - `0x10` = FF z niczym w dolnym nibble; `0x11` = 17 (0x11) = długość.
   - Pierwszy bajt danych to `0x11`, drugi `0x57` (`W`)… do `0x33` (`3`).
3. Odbiorca wysyła **Flow Control** `30 00 00` (CTS, BS=0, STmin=0).
4. Zbuduj **Consecutive Frames** po 7 B:
   - CF1 (SN=1): `21 34 35 36 37 38 39 30`
   - CF2 (SN=2): `22 31 32 33 34 00 00 00` (ostatnie 4 B + pad)
5. Wyślij te ramki ręcznie (`cansend` lub `bus.send`) i obejrzyj w `candump`.
6. Zaimplementuj w `uds_raw.py` funkcję `send_isotp(payload)` oraz w `ecu_sim.py`
   `recv_isotp()`, a następnie **to samo** zrób przez `can-isotp` i porównaj log.
7. Napisz test: wyślij payload 17 B, odbierz z powrotem, porównaj z oryginałem.

## Kody / bajty

| Ramka | Bajty                     | Rola                    |
| ----- | ------------------------- | ----------------------- |
| FF    | `10 11 57 44 42 31 32 33` | start, 6 B danych       |
| FC    | `30 00 00`                | pozwolenie na nadawanie |
| CF1   | `21 34 35 36 37 38 39 30` | bajty 7–13              |
| CF2   | `22 31 32 33 34 00 00 00` | bajty 14–17 + pad       |

Podpowiedź: liczba CF = ceil((len − 6) / 7). Dla 17 B → ceil(11/7) = 2.

## Definicja ukończenia

- Ręcznie wysłany 17-B VIN dociera w całości i widać całą sekwencję FF/FC/CF w `candump`.
- Rozumiesz, czemu SN zawija 15→0 i czemu jest pad.
- Wersja przez `can-isotp` daje identyczny efekt na magistrali.

## Pułapki

- Pomylenie kolejności nibbli w FF (`0x11` to PEŁNA długość 17, nie „1 i 1").
- Brak FC po stronie odbiorcy → nadawca (w trybie wait) nigdy nie wyśle CF.
- Zły SN → odbiorca odrzuca CF i zgłasza błąd sekwencji.
- Zapomniany pad → krótsza ramka niż 8 B (w vcan działa, ale odbiega od realiów).

## Todos

### Nadawca (`lib.py`)

- [x] single frame message zaimplementować
- [x] zaimplementować header dla FF
- [x] wysłanie FF
- [x] waiter na FC
- [x] chunkowanie paczki
- [x] dodanie paddingu
- [ ] wpiąć `wait_for_fc` przed wysłaniem CF (test: bez FC → `TimeoutError`)
- [ ] obsłużyć statusy WT (`1`) i OVFLW (`2`) zamiast tylko CTS
- [ ] (opcjonalnie) respektować STmin między CF
- [ ] (opcjonalnie) długość > 0xFFF — FF escape z 4-bajtową długością

### Odbiorca (`listener.py` / `recv_isotp`)

- [x] SF → zwróć dane
- [x] FF → odczytaj 12-bitową długość, zapisz pierwsze 6 B, wyślij FC
      `30 00 00` na `RX`
- [x] bufor i dopisywanie danych z CF
- [x] walidacja SN (`(prev + 1) & 0x0F`),
- [x] zakończ po `expected_len` i utnij pad (długość z FF, nie z DLC)
- [x] nowy FF/SF w trakcie składania - detekcja
- [x] timeout `N_Cr` między CF
- [ ] (opcjonalnie) FC z BS/STmin innym niż 0

### Weryfikacja

- [x] implementacja przez `can-isotp` i porównanie sekwencji na `candump`

# Wnioski

- tylko paddingi się różnią, trochę niespójnie to zrobiłem bo FC u mnie nie ma paddingu a CF już tak
- implementacja jest prosta choć ma kilka rzeczy do poprawy żeby wspierać pełen standard
- kernelowe biblioteki mega ułatwiają życie i jeszcze działają szybciej - brać i używać tak po prostu
