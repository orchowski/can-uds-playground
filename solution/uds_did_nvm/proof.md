request: 22 f1 90
response: 62 f1 90 57 44 44 32 30 35 30 34 32 31 52 31 32 33 34 35 39
^
status: positive response
request: 22 f1 86 f1 90
response: 62 f1 86 01 f1 90 57 44 44 32 30 35 30 34 32 31 52 31 32 33 34 35 39
status: positive response
request: 22 12 34
response: 7f 22 31
status: negative response: NRC 0x31 (REQUEST_OUT_OF_RANGE)
request: 2e f1 90 57 44 44 32 30 35 30 34 32 31 52 31 32 33 34 35 36
^
response: 7f 2e 7f
status: negative response: NRC 0x7F (SERVICE_NOT_SUPPORTED_IN_ACTIVE_SESSION)
request: 10 03
response: 50 03 00 32 01 f4
status: positive response
request: 2e f1 90 57 44 44 32 30 35 30 34 32 31 52 31 32 33 34 35 36
response: 6e f1 90
status: positive response
SLEEP 6s to get back do default session
request: 22 f1 90
response: 62 f1 90 57 44 44 32 30 35 30 34 32 31 52 31 32 33 34 35 36
^
status: positive response
