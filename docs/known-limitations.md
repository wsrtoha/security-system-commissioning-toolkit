# Known limitations

These limits apply to version 0.2.0.

| ID | Limitation |
|---|---|
| L-1 | All data is synthetic. The rules have not been compared with any real commissioning process. |
| L-2 | READY_FOR_REVIEW is not acceptance, certification or permission to commission equipment. |
| L-3 | The program tests no equipment. A record holds what somebody says they observed. |
| L-4 | Omitted, forged or misdated records and missing items cannot be detected. Nothing is signed. |
| L-5 | No history is kept. Each run sees only the packet it is given, so a reused revision goes unnoticed. |
| L-6 | Three checks and four kinds of record cannot describe most real systems. |
| L-7 | Records have a day and no time. A site test and a retest on one day are a conflict even when both passed. |
| L-8 | A conflict cannot be cleared inside a packet. The facts have to be corrected and submitted again. |
| L-9 | If standard output fails partway, the reader may hold an incomplete line. The same can happen after Ctrl-C during the write. Exit 3 or 130 is the only reliable sign. |
| L-10 | Python can fail before `commission.py` starts, for example when standard input is a directory. Python then prints its own message and exit code. Ctrl-C behaves the same way while Python starts, while it compiles and loads `commission.py`, or while it shuts down. |
| L-11 | Up to 16384 bytes, the program waits until the sender closes the stream. It has no timeout. Byte 16385 is refused at once. |
| L-12 | The demonstration runner trusts the parent of its output directory. Another user who can change that parent during the run could redirect the files. |
| L-13 | A killed demonstration run can leave partial output behind. Ctrl-C after the runner's final interrupt check leaves the complete output. While Python starts or shuts down, Ctrl-C can end the runner with Python's own message and exit code. |
| L-14 | Several failed site tests of an item on one day count once, and so do several failed retests. The records cannot distinguish repeat attempts from duplicate entries. |
