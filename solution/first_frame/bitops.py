# Bit operations w Pythonie — ściąga do CAN/UDS.
# Uruchom: .venv/bin/python bitops.py
#
# Wszystkie liczby w Pythonie są intami o dowolnej precyzji (bez przepełnienia).
# Hex to tylko zapis: 0x10 == 16 == 0b0001_0000. Operacje działają na liczbach.


def show(label, value, width=8):
    """Wypisuje liczbę w dec/hex/bin, żeby zobaczyć, co się dzieje z bitami."""
    print(f"{label:<34} dec={value:<6} hex=0x{value:0{width // 4}X}  bin=0b{value:0{width}b}")


# ---------------------------------------------------------------------------
# 1. Zapisy tej samej liczby (konwersje int <-> napis <-> bajty)
# ---------------------------------------------------------------------------
print("== 1. konwersje ==")

n = 0x7E0
show("0x7E0", n, width=12)
assert n == 2016
assert int("7E0", 16) == n               # napis hex -> int
assert int("11111100000", 2) == n        # napis bin -> int
assert f"{n:X}" == "7E0"                 # int -> napis hex (wielkie litery)
assert f"{n:03X}" == "7E0"               # szerokość 3, dopełnienie zerami
assert f"{n:b}" == "11111100000"         # int -> napis bin

# Bajty: kluczowa para funkcji.
raw = bytes.fromhex("10 03")             # napis hex (spacje dozwolone) -> bytes
assert raw == b"\x10\x03"
assert raw.hex() == "1003"               # bytes -> napis hex (małe litery!)
assert list(raw) == [0x10, 0x03]         # bytes -> lista intów
assert raw[0] == 0x10                    # indeks daje int, nie bytes

# int <-> bytes z jawnym endianness (kolejnością bajtów).
assert int.from_bytes(b"\x12\x34", "big") == 0x1234      # pierwszy bajt = starszy
assert int.from_bytes(b"\x12\x34", "little") == 0x3412   # pierwszy bajt = młodszy
assert (0x1234).to_bytes(2, "big") == b"\x12\x34"
assert (0x1234).to_bytes(2, "little") == b"\x34\x12"
print("konwersje OK\n")


# ---------------------------------------------------------------------------
# 2. Operatory bitowe
# ---------------------------------------------------------------------------
print("== 2. operatory ==")

a, b = 0b1100, 0b1010
assert (a & b) == 0b1000      # AND — bit zostaje, gdy w OBU jest 1 (maska)
assert (a | b) == 0b1110      # OR  — bit zostaje, gdy w KTÓRYMKOLWIEK jest 1
assert (a ^ b) == 0b0110      # XOR — bit zostaje, gdy bity są RÓŻNE
assert (~a & 0xFF) == 0b11110011  # NOT — odwraca; &0xFF obcina do 8 bitów
assert (a << 1) == 0b11000    # shift left: przesuwa bity w lewo (= *2)
assert (a >> 1) == 0b0110     # shift right: przesuwa bity w prawo (= //2)
show("0b1100 & 0b1010", a & b, 4)
show("0b1100 | 0b1010", a | b, 4)
show("0b1100 ^ 0b1010", a ^ b, 4)
show("~0b1100 & 0xFF", ~a & 0xFF)
print("operatory OK\n")


# ---------------------------------------------------------------------------
# 3. Maski — wyciąganie i ustawianie konkretnych bitów
# ---------------------------------------------------------------------------
print("== 3. maski ==")

word = 0xAB12
low_byte = word & 0x00FF                 # maska 0xFF = zostaw młodszy bajt
high_byte = (word >> 8) & 0xFF            # przesuń, potem zamaskuj
assert low_byte == 0x12
assert high_byte == 0xAB
show("word", word, 16)
show("word & 0x00FF", low_byte)
show("(word >> 8) & 0xFF", high_byte)

byte = 0b1011_0110
high_nibble = (byte >> 4) & 0x0F          # górne 4 bity
low_nibble = byte & 0x0F                  # dolne 4 bity
assert high_nibble == 0xB
assert low_nibble == 0x6
show("high_nibble", high_nibble, 4)
show("low_nibble", low_nibble, 4)

flags = 0b0000_0000
flags |= (1 << 3)                          # ustaw bit 3
assert flags == 0b0000_1000
flags |= (1 << 0)                          # ustaw bit 0
assert flags == 0b0000_1001
flags &= ~(1 << 3)                         # wyczyść bit 3 (~(1<<3) = maska z zerem na bicie 3)
assert flags == 0b0000_0001
flags ^= (1 << 0)                          # przełącz bit 0
assert flags == 0
assert bool(flags & (1 << 0)) is False     # sprawdź bit 0
print("maski OK\n")


# ---------------------------------------------------------------------------
# 4. CAN/UDS — realne zastosowania
# ---------------------------------------------------------------------------
print("== 4. CAN/UDS ==")

# 4a. UDS: odpowiedź pozytywna = SID + 0x40 (dla SID 0x10..0x3E).
sid = 0x10
positive = sid | 0x40                      # 0x10 -> 0x50 (OR 0x40 == +0x40, bo bit 6 był 0)
assert positive == 0x50
show("SID 0x10 | 0x40", positive)

# 4b. ISO-TP Single Frame: bajt 0 = 0x0L, gdzie L = długość (1..7).
payload = bytes.fromhex("1003")
pci = len(payload) & 0x0F                  # długość w dolnym nibblu
assert pci == 0x02
sf = bytes([pci]) + payload                # 02 10 03
assert sf.hex() == "021003"
print("SF:", sf.hex())

# 4c. ISO-TP First Frame: 12-bit długość rozłożona na dwa bajty.
length = 17                                # np. 17-bajtowy VIN
b0 = 0x10 | ((length >> 8) & 0x0F)         # typ FF + starsze 4 bity długości
b1 = length & 0xFF                         # młodsze 8 bitów długości
assert (b0, b1) == (0x10, 0x11)
# Odczyt z powrotem:
decoded = ((b0 & 0x0F) << 8) | b1          # (starsze 4 bity << 8) | młodsze 8
assert decoded == length
show("FF length", decoded, 16)

# 4d. DTC: status to pole bitowe (bit0 testFailed, bit3 confirmedDTC).
status = 0
status |= 1 << 0                           # testFailed
status |= 1 << 3                           # confirmedDTC
assert status == 0x09
assert bool(status & (1 << 0))             # testFailed?
assert not (status & (1 << 1))             # pendingDTC?
assert bool(status & (1 << 3))             # confirmedDTC?
show("DTC status", status)

# 4e. 11-bitowy arbitration ID: użyteczne bity to dolne 11.
ext_id = 0x1ABCDEF
std_id = ext_id & 0x7FF                    # 0x7FF = 11 jedynek
assert std_id == 0x5EF
show("ext_id & 0x7FF", std_id, 11)

# 4f. XOR checksum — prosty przykład mieszania bitów.
data = bytes.fromhex("1003")
checksum = 0
for byte in data:
    checksum ^= byte
assert checksum == 0x13
show("XOR checksum", checksum)

# 4g. Maska na seed (przykład z SecurityAccess).
seed = 0xDEADBEEF
key = (seed & 0xFFFF) ^ 0x5A5A             # weź dolne 16 bitów i zamieszaj XOR-em
show("seed & 0xFFFF", seed & 0xFFFF, 16)
show("key", key, 16)

print("CAN/UDS OK")
print("\nWszystkie asercje przeszły.")
