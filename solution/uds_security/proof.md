╰─$ uv run ecu_sim
ECU listens on 0x7E0...
request: 27 01
response: 7f 27 7f
request: 10 03
session 3
response: 50 03 00 32 01 f4
request: 27 02 00 00 00 00 00 00 00 00
response: 7f 27 24
request: 27 01
response: 67 01 53 d4 a3 0e cf 98 59 84
request: 27 02 97 2d 9a be 42 a8 1a 96
response: 67 02
request: 2e f1 90 57 44 44 32 30 35 30 34 32 31 52 31 32 33 34 35 36
session used for write : 3
response: 6e f1 90
request: 27 01
response: 67 01 a2 26 7b c7 e3 90 c0 f4
request: 27 02 00 00 00 00 00 00 00 00
response: 7f 27 35
request: 27 02 00 00 00 00 00 00 00 00
response: 7f 27 35
request: 27 02 00 00 00 00 00 00 00 00
response: 7f 27 36
request: 27 01
response: 7f 27 36
request: 10 01
session 1
response: 50 01 00 32 01 f4
request: 10 03
session 3
response: 50 03 00 32 01 f4
request: 27 01
response: 67 01 51 90 4c 63 65 fe c3 74
request: 27 02 5d a2 c5 34 8f a1 d4 bb
response: 67 02
Session timeout - turning back to default
request: 2e f1 90 57 44 44 32 30 35 30 34 32 31 52 31 32 33 34 35 36
session used for write : 1
response: 7f 2e 7f

╰─$ uv run uds_raw ./scenarios/06_security.txt
request: 27 01
response: 7f 27 7f
status: negative response: NRC 0x7F (SERVICE_NOT_SUPPORTED_IN_ACTIVE_SESSION)
request: 10 03
response: 50 03 00 32 01 f4
status: positive response
request: 27 02 00 00 00 00 00 00 00 00
response: 7f 27 24
status: negative response: NRC 0x24 (REQUEST_SEQUENCE_ERROR)
request: 27 01
response: 67 01 53 d4 a3 0e cf 98 59 84
status: positive response
request: 27 02 97 2d 9a be 42 a8 1a 96
response: 67 02
status: positive response
request: 2e f1 90 57 44 44 32 30 35 30 34 32 31 52 31 32 33 34 35 36
response: 6e f1 90
status: positive response
request: 27 01
response: 67 01 a2 26 7b c7 e3 90 c0 f4
status: positive response
request: 27 02 00 00 00 00 00 00 00 00
response: 7f 27 35
status: negative response: NRC 0x35 (INVALID_KEY)
request: 27 02 00 00 00 00 00 00 00 00
response: 7f 27 35
status: negative response: NRC 0x35 (INVALID_KEY)
request: 27 02 00 00 00 00 00 00 00 00
response: 7f 27 36
status: negative response: NRC 0x36 (EXCEEDED_NUMBER_OF_ATTEMPTS)
request: 27 01
response: 7f 27 36
status: negative response: NRC 0x36 (EXCEEDED_NUMBER_OF_ATTEMPTS)
request: 10 01
response: 50 01 00 32 01 f4
status: positive response
request: 10 03
response: 50 03 00 32 01 f4
status: positive response
request: 27 01
response: 67 01 51 90 4c 63 65 fe c3 74
status: positive response
request: 27 02 5d a2 c5 34 8f a1 d4 bb
response: 67 02
status: positive response
request: 2e f1 90 57 44 44 32 30 35 30 34 32 31 52 31 32 33 34 35 36
response: 7f 2e 7f
status: negative response: NRC 0x7F (SERVICE_NOT_SUPPORTED_IN_ACTIVE_SESSION)

╰─$ candump vcan0 130 ↵
vcan0 7E0 [8] 02 27 01 00 00 00 00 00
vcan0 7E8 [8] 03 7F 27 7F 00 00 00 00
vcan0 7E0 [8] 02 10 03 00 00 00 00 00
vcan0 7E8 [8] 06 50 03 00 32 01 F4 00
vcan0 7E0 [8] 10 0A 27 02 00 00 00 00
vcan0 7E8 [8] 30 00 00 00 00 00 00 00
vcan0 7E0 [8] 21 00 00 00 00 00 00 00
vcan0 7E8 [8] 03 7F 27 24 00 00 00 00
vcan0 7E0 [8] 02 27 01 00 00 00 00 00
vcan0 7E8 [8] 10 0A 67 01 53 D4 A3 0E
vcan0 7E0 [8] 30 00 00 00 00 00 00 00
vcan0 7E8 [8] 21 CF 98 59 84 00 00 00
vcan0 7E0 [8] 10 0A 27 02 97 2D 9A BE
vcan0 7E8 [8] 30 00 00 00 00 00 00 00
vcan0 7E0 [8] 21 42 A8 1A 96 00 00 00
vcan0 7E8 [8] 02 67 02 00 00 00 00 00
vcan0 7E0 [8] 10 14 2E F1 90 57 44 44
vcan0 7E8 [8] 30 00 00 00 00 00 00 00
vcan0 7E0 [8] 21 32 30 35 30 34 32 31
vcan0 7E0 [8] 22 52 31 32 33 34 35 36
vcan0 7E8 [8] 03 6E F1 90 00 00 00 00
vcan0 7E0 [8] 02 27 01 00 00 00 00 00
vcan0 7E8 [8] 10 0A 67 01 A2 26 7B C7
vcan0 7E0 [8] 30 00 00 00 00 00 00 00
vcan0 7E8 [8] 21 E3 90 C0 F4 00 00 00
vcan0 7E0 [8] 10 0A 27 02 00 00 00 00
vcan0 7E8 [8] 30 00 00 00 00 00 00 00
vcan0 7E0 [8] 21 00 00 00 00 00 00 00
vcan0 7E8 [8] 03 7F 27 35 00 00 00 00
vcan0 7E0 [8] 10 0A 27 02 00 00 00 00
vcan0 7E8 [8] 30 00 00 00 00 00 00 00
vcan0 7E0 [8] 21 00 00 00 00 00 00 00
vcan0 7E8 [8] 03 7F 27 35 00 00 00 00
vcan0 7E0 [8] 10 0A 27 02 00 00 00 00
vcan0 7E8 [8] 30 00 00 00 00 00 00 00
vcan0 7E0 [8] 21 00 00 00 00 00 00 00
vcan0 7E8 [8] 03 7F 27 36 00 00 00 00
vcan0 7E0 [8] 02 27 01 00 00 00 00 00
vcan0 7E8 [8] 03 7F 27 36 00 00 00 00
vcan0 7E0 [8] 02 10 01 00 00 00 00 00
vcan0 7E8 [8] 06 50 01 00 32 01 F4 00
vcan0 7E0 [8] 02 10 03 00 00 00 00 00
vcan0 7E8 [8] 06 50 03 00 32 01 F4 00
vcan0 7E0 [8] 02 27 01 00 00 00 00 00
vcan0 7E8 [8] 10 0A 67 01 51 90 4C 63
vcan0 7E0 [8] 30 00 00 00 00 00 00 00
vcan0 7E8 [8] 21 65 FE C3 74 00 00 00
vcan0 7E0 [8] 10 0A 27 02 5D A2 C5 34
vcan0 7E8 [8] 30 00 00 00 00 00 00 00
vcan0 7E0 [8] 21 8F A1 D4 BB 00 00 00
vcan0 7E8 [8] 02 67 02 00 00 00 00 00
vcan0 7E0 [8] 10 14 2E F1 90 57 44 44
vcan0 7E8 [8] 30 00 00 00 00 00 00 00
vcan0 7E0 [8] 21 32 30 35 30 34 32 31
vcan0 7E0 [8] 22 52 31 32 33 34 35 36
vcan0 7E8 [8] 03 7F 2E 7F 00 00 00 00
