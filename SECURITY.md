# Security

## What a run can do

One run of `commission.py` reads at most 16385 bytes from standard input and writes one line to standard output. It opens no other file for data, starts no process and uses no network. It contacts no equipment. The rules ignore the clock and the environment. Tests check this with a Python audit hook and a review of the source.

`demo/run_demo.py` starts `commission.py` as a child process. With `--output` it also creates one new directory with two files. The parent of that directory must be one that no hostile user can change during the run.

## Untrusted input

- Input is treated as hostile text. Size and nesting are bounded before the JSON decoder runs.
- Any malformed byte, duplicate key, wrong type, wrong link or value out of range rejects the whole packet.
- Error messages are fixed strings. Input never reaches an error message.
- A valid report holds only device and issue numbers, integers and words from fixed lists, so it cannot carry free text.

The Python interpreter and the checkout are trusted. A changed `commission.py` or a hostile interpreter is out of scope.

## The trust boundary of a report

Validation checks the form of a packet, not its truth. Anyone who can edit the file can remove a failed test or a whole device. Protect the packet and its history outside this program.

Do not connect the output to an automatic action. READY_FOR_REVIEW gives no permission to commission, arm or accept a system.

## Reporting a problem

Open an issue in this repository. Use invented packets like those in `examples/`. Please leave out real site names, device lists, maps, credentials and logs.
