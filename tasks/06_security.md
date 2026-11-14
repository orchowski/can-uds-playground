# Zadanie 6 — SecurityAccess (0x27): Seed & Key

## Cel

Zrozumieć mechanizm challenge–response oraz kody błędów bezpieczeństwa
(licznik prób, blokada czasowa). To „brama" do operacji zapisu.

## Wymagania wstępne

- Ukończone Zadanie 5 (wiesz, że zapis wymaga `unlocked`).

## Teoria

- Subfunkcje parzyste/nieparzyste: `01` requestSeed (nieparzysta),
  `02` sendKey (parzysta = seed+1 → para challenge/response).
- Przepływ: tester prosi seed (`27 01`) → ECU zwraca losowy seed →
  tester liczy klucz → wysyła (`27 02 <key>`) → ECU weryfikuje → `unlocked`.
- Tu klucz = `HMAC-SHA256(secret, seed)[:8]` (w realnym ECU algorytm jest tajny).
- Błędy:
  - klucz bez wcześniejszego seeda → `0x24` requestSequenceError,
  - zły klucz → `0x35` invalidKey,
  - przekroczenie liczby prób (np. 3) → `0x36` exceededNumberOfAttempts,
  - potem blokada czasowa (np. 10 s) → `0x37` requiredTimeDelayNotExpired,
  - operacja bez odblokowania → `0x33` securityAccessDenied.
- Security dostępne tylko w extended (`27 01` w default → `0x7F`).

## Kroki

1. Stan i sekret:
   ```python
   SECRET = b"mercedes-eol-secret"
   MAX_ATTEMPTS = 3
   LOCKOUT_S = 10
   ```
2. `27 01` — generuj seed:
   ```python
   @handler(0x27)
   def security_access(req):
       sub = req[1]
       if ecu.session != 0x03:
           raise UdsError(0x7F)
       if sub == 0x01:
           check_lockout()
           ecu.seed = os.urandom(8)
           return bytes([0x67, 0x01]) + ecu.seed
       if sub == 0x02:
           return verify_key(req[2:])
       raise UdsError(0x12)
   ```
3. `27 02` — weryfikacja klucza:
   ```python
   def verify_key(key):
       if ecu.seed is None:
           raise UdsError(0x24)              # key bez seed
       expected = hmac.new(SECRET, ecu.seed, hashlib.sha256).digest()[:8]
       if key == expected:
           ecu.unlocked = True
           ecu.seed = None
           ecu.attempts = 0
           return bytes([0x67, 0x02])
       ecu.attempts += 1
       ecu.seed = os.urandom(8)             # nowy seed po nieudanej próbie
       if ecu.attempts >= MAX_ATTEMPTS:
           ecu.lockout_until = time.monotonic() + LOCKOUT_S
           raise UdsError(0x36)
       raise UdsError(0x35)
   ```
4. Reset blokady/uprawnień w `0x10 01` i `0x11 01`.

## Kody / bajty

| Żądanie | Odpowiedź | Warunek |
|---|---|---|
| `27 01` (default) | `7F 27 7F` | zła sesja |
| `27 01` (ext) | `67 01 <8B seed>` | OK |
| `27 02 <zły key>` | `7F 27 35` | zły klucz |
| `27 02 <key>` bez seed | `7F 27 24` | zła kolejność |
| 3× zły klucz | `7F 27 36` | przekroczone próby |
| próba w lockoucie | `7F 27 37` | trwa blokada |
| `27 02 <dobry key>` | `67 02` | unlocked |

## Definicja ukończenia

- Pełna pętla seed → HMAC → key → `unlocked`; kolejne `2E F1 90` przechodzi.
- Zły klucz 3× wywołuje `0x36`, a próba w czasie blokady `0x37`.
- `10 01` oraz timeout S3 ponownie blokują dostęp.

## Pułapki

- Po nieudanej próbie ECU **generuje nowy seed** — klient musi pobrać go ponownie.
- Blokada czasowa mierzona `time.monotonic()`, nie zegarem ściennym.
- `secret` trzymaj w jednym miejscu współdzielonym przez `ecu_sim.py` i `uds_raw.py`.
