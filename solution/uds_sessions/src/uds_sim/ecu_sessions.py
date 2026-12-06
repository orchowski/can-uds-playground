class UdsError(Exception):
    def __init__(self, nrc: int):
        super().__init__(f"NRC 0x{nrc:02X}")
        self.nrc = nrc


def handle_tester_present(payload: bytes) -> bytes:
    return bytes.fromhex("7E00")
