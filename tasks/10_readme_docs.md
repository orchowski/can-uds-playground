# Zadanie 10 — Dokumentacja i adnotowany log candump

## Cel

Zamienić repo w materiał, który **opowiada historię** — od surowej ramki do raportu
EOL. Dowieść zrozumienia, nie tylko kodu.

## Wymagania wstępne

- Ukończone Zadania 0–9.

## Kroki

1. Zrób zrzut magistrali w trakcie testów:
   ```bash
   candump -l vcan0          # zapis do pliku candump-*.log
   ```
   Odetnij interesujący fragment (np. sekwencję commissioning) do `docs/candump_example.log`.
2. W `README.md` osadź log z **adnotacjami** przy każdej linii, np.:
   ```
   7E0#1003            # żądanie: sesja extended
   7E8#5003003201F4    # odp: 50, P2=50ms, P2*=5000ms
   7E0#2701            # żądanie seed
   7E8#6701A1B2C3D4E5F6  # odp: 67 01 + 8B seed
   7E0#10010000000000  # (uwaga: tu np. TesterPresent 3E)
   7E0#2E...           # zapis VIN -> FF/FC/CF
   ```
3. Dodaj do README:
   - diagram warstw L1/L2 → L3/L4 → L7 i mapowanie `0x7E0/0x7E8`,
   - tabelę DID-ów i użytych NRC (skopiuj z CHEATSHEET i zawęź do projektu),
   - sekwencję commissioning jako listę komend,
   - wyniki `pytest -v` (PASS/FAIL),
   - roadmap (STM32, CAN FD, DoIP, flashowanie `0x34/0x36/0x37`, xCP).
4. Zaznacz wprost kompromis: **płaska struktura** = szybka nauka, ale zanim
   przeniesiesz logikę na STM32, rozdziel `uds_server` (logika) od `transport`
   (socket). To uczciwa, świadoma decyzja — warto ją nazwać.

## Definicja ukończenia

- `README.md` zawiera adnotowany log z widocznym FF/FC/CF.
- Tabele DID/NRC i sekwencja commissioning są zgodne z zachowaniem `ecu_sim.py`.
- Wynik `pytest -v` wklejony do README.
- Roadmap wylicza następne kroki nauki.

## Pułapki

- Nie wklejaj całego `candump` — wybierz reprezentatywny fragment i skomentuj bajty.
- Zadbaj, by adnotacje zgadzały się faktycznie z wysyłanymi bajtami.
- Trzymaj wersje bibliotek w `requirements.txt` aktualne względem tego, co działało.
