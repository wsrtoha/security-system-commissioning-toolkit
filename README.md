# Security system commissioning lab

A synthetic punch list has four items: a door contact, two cameras and a help point. Camera D04 passed its retest on day 8. Camera D02 has a repair report from day 7 and nothing after it, so its issue stays in the queue whatever D04 did. The help point was repaired, passed its retest and failed again two days later. This offline Python lab reads such a list and names the next evidence each item needs.

Version 0.2.0. Every device, record and rule is invented. The program reads one JSON document and prints one line. It contacts no equipment, and a report is not permission to commission anything.

## Quick start

Python 3.11 to 3.13, no packages to install. From the repository root in a POSIX shell or `cmd` (on Windows, use `python` if `python3` is not found):

```
python3 -B commission.py < examples/punch-list.json
```

Output, exit code 1:

```
{"decision":"HOLD","items":[{"check":"CONTACT","device":"D01","issue":"I01","next":"HUMAN_REVIEW","retest_failures":0,"site_failures":0,"state":"READY_FOR_REVIEW"},{"check":"VIDEO","device":"D02","issue":"I02","next":"LINKED_RETEST","retest_failures":0,"site_failures":1,"state":"RETEST_REQUIRED"},{"check":"CALL","device":"D03","issue":"I03","next":"REPORT_FIX","retest_failures":0,"site_failures":2,"state":"OPEN"},{"check":"VIDEO","device":"D04","issue":"I04","next":"HUMAN_REVIEW","retest_failures":0,"site_failures":1,"state":"READY_FOR_REVIEW"}],"revision":2}
```

## Worked case: the punch list

| Item | Issue | Records | State | Site failures | Retest failures | Next |
|---|---|---|---|---|---|---|
| D01 CONTACT | I01 | factory pass day 1, site pass day 5 | READY_FOR_REVIEW | 0 | 0 | HUMAN_REVIEW |
| D02 VIDEO | I02 | factory pass day 1, site fail day 5, repair day 7 | RETEST_REQUIRED | 1 | 0 | LINKED_RETEST |
| D03 CALL | I03 | factory pass day 1, site fail day 5, repair day 6, retest pass day 8, site fail day 10 | OPEN | 2 | 0 | REPORT_FIX |
| D04 VIDEO | I04 | factory pass day 1, site fail day 5, repair day 7, retest pass day 8 | READY_FOR_REVIEW | 1 | 0 | HUMAN_REVIEW |

The decision is HOLD, because two items are unfinished.

D02 needs its own retest, linked to I02. A retest record for D02 that names I04 makes the whole packet invalid, and a passing record for D04 counts for D04 only.

D03 was ready after day 8. The failure on day 10 opens a new cycle under the same issue number. The old repair and the old retest no longer count.

The `punch-list-complete` scenario adds three records: a D02 retest on day 11, a D03 repair on day 11 and a D03 retest on day 12. All four items are then ready for a person to review.

## States and the next evidence

| State | Meaning | Next |
|---|---|---|
| CONFLICT | the records of one day contradict each other | RECONCILE |
| FACTORY_REQUIRED | no factory result | FACTORY_TEST |
| FACTORY_FAILED | the factory test failed | NEW_REVISION |
| SITE_REQUIRED | the factory test passed, no site pass after the factory day yet | SITE_TEST |
| OPEN | a failure waits for a repair report | REPORT_FIX |
| RETEST_REQUIRED | a repair was reported, no linked retest has passed since | LINKED_RETEST |
| READY_FOR_REVIEW | the evidence for this item is complete | HUMAN_REVIEW |

The first three states come first and block all site credit. For the other four, each later day moves an item at most once. `-` means that nothing changes.

| State at the start of the day | Site or retest failure | Repair report | Site pass | Retest pass |
|---|---|---|---|---|
| SITE_REQUIRED | OPEN | - | READY_FOR_REVIEW | - |
| OPEN | - | RETEST_REQUIRED | - | - |
| RETEST_REQUIRED | OPEN | - | - | READY_FOR_REVIEW |
| READY_FOR_REVIEW | OPEN | RETEST_REQUIRED | - | - |

## Why a repair needs a linked retest

A repair report says that somebody did something. It does not say that the item works. Only a passing RETEST that carries the issue number closes the issue. It must come on a later day than the repair report, and a new repair report before or on the retest day restarts the wait. An ordinary site pass carries no issue number, so it closes nothing. `examples/recovery.json` holds the shortest complete cycle.

A camera passes its site test on day 5. A technician reports a repair on day 7. The earlier pass cannot verify that work. The item goes back to RETEST_REQUIRED and the packet stays on HOLD until a later linked retest passes. The same rule applies when the day 5 pass was itself a retest.

## Days have no internal order

Records carry a day and no time. The rules for one day follow from that:

- A site pass and repair on the same day require a later linked retest. A repair alone cannot replace the initial site test.
- A failure takes priority over a repair report on the same day.
- A retest on the day of a repair report cannot confirm that repair.
- PASS and FAIL of the same test on one day are a conflict. So are a site test and a retest of one item on one day.

A conflict stays visible whatever comes later. Someone has to correct the facts outside the lab and submit the packet again.

## Before the factory pass

Site work earns credit only after the factory day. A site pass, retest or repair on or before the factory day earns nothing. A failure on or before the factory day still opens the issue:

```
python3 -B commission.py < examples/early-failure.json
```

In this file the contact failed on site on day 1, passed the factory test on day 3 and passed on site on day 5. The state is OPEN. It needs a repair report and a linked retest after day 3.

`site_failures` and `retest_failures` count distinct days with a failed site test and a failed retest, respectively, for each item. Both include early failures and conflicting days. Duplicate records count once. A later pass keeps both counts. One failed site test followed by failed retests on three different days gives 1 and 3.

## Input

One JSON object of at most 16384 bytes, with exactly these fields. All limits are inclusive.

| Field | Value |
|---|---|
| `version` | 1 |
| `revision` | 1 to 99 |
| `items` | 1 to 12 objects |
| `events` | 0 to 64 objects, counted before duplicates are removed |
| item and event `device` | `D01` to `D99` |
| item and event `check` | `CONTACT`, `VIDEO` or `CALL` |
| item `issue` | `I01` to `I99`, used by one item only |
| event `revision` | the packet revision |
| event `day` | 0 to 3650 |

A device and a check form one item, and each pair appears once. The issue number is reserved for that item. It does not mean that a fault exists.

| `event` | `result` | `link` |
|---|---|---|
| `FACTORY` | `PASS` or `FAIL` | `NONE` |
| `SITE` | `PASS` | `NONE` |
| `SITE` | `FAIL` | the issue of the item |
| `FIX` | `REPORTED` | the issue of the item |
| `RETEST` | `PASS` or `FAIL` | the issue of the item |

An item has one factory day per revision. Factory records on two different days make the packet invalid. A new factory session needs a new revision and a complete new packet.

One bad record rejects the whole packet, wherever it stands. The error message never repeats the input.

| Exit | Output |
|---|---|
| 0 | the report, with READY_FOR_REVIEW for every item |
| 1 | the report, with HOLD |
| 2 | `{"error":"INVALID"}`, or `{"error":"USAGE"}` if any argument was given |
| 3 | `{"error":"IO_ERROR"}` if standard input failed. If standard output failed, do not rely on any output |
| 130 | interrupted by Ctrl-C. Do not rely on any output |

## What the report trusts

The packet is taken as true and complete. Items, links, dates and results are assertions that nobody has verified. The program cannot detect a forged record, a reused revision or a missing device.

Two pairs of scenarios show the effect. A contact that failed on day 8 is OPEN in `late-failure`. The same file without that record is READY_FOR_REVIEW in `failure-omitted`. In `items-omitted`, the punch list above loses its two unfinished items and the decision becomes READY_FOR_REVIEW.

## Safety boundary

Use this lab to study how evidence is tracked. It gives no instructions for changing equipment and holds no real system details. READY_FOR_REVIEW asks a person to look at the evidence. It does not certify safety or accept a system.

## Architecture

```mermaid
flowchart LR
    input["one packet as JSON"] --> parse["parse: strict JSON, 16384 bytes"]
    parse --> validate["validate: fields, items, links and factory days"]
    validate --> group["group: records by item and day"]
    group --> conflict["conflict: any contradictory day"]
    conflict -->|none| factory["factory: pass, fail or missing"]
    factory -->|pass| days["days: one state change per later day"]
    conflict -->|found| row["row: state, site and retest failures, next evidence"]
    factory -->|fail or missing| row
    days --> row
    row --> decision["decision: HOLD or READY_FOR_REVIEW"]
    decision --> person["report for a human reviewer"]
    parse -->|refused| invalid["INVALID, exit 2"]
    validate -->|refused| invalid
```

`parse`, `validate` and `analyze` in `commission.py` are pure functions.

## Demonstration

```
python3 -B demo/run_demo.py
```

Twenty-three scenarios run through the real command and are compared with literal expected answers. The committed output is in [demo/results/summary.md](demo/results/summary.md), and [docs/demo-guide.md](docs/demo-guide.md) explains how to reproduce it.

## Testing

```
python3 -B -W always::ResourceWarning -m unittest discover -s tests
python3 tests/privacy_scan.py
```

The suite runs 125 frozen acceptance cases through the command. The original inputs, exit codes and fields stay fixed. A separate fixture supplies the added fields for each valid report. The suite also checks all 1296 four-day histories and 128 same-day combinations against literal tables, and all 49 pairs of states on two items. A second implementation must also agree on 4000 random histories. [docs/requirements-to-tests.md](docs/requirements-to-tests.md) maps each requirement to its tests.

Run `python3 tests/privacy_scan.py --self-test` on Linux, because it checks Unix permissions and named pipes. The credential gate needs `detect-secrets` 1.5.0: `python3 tests/credential_gate.py`, then the same with `--unfiltered`.

## Provenance

This is personal work with invented data. The implementation is AI-assisted: AI models wrote the code, tests and documents from a written specification, and the author directed the work. No real commissioning form, site, log or work order was used. [docs/review-history.md](docs/review-history.md) records what was checked, [docs/assumptions.md](docs/assumptions.md) explains the rules and [docs/known-limitations.md](docs/known-limitations.md) lists what the tool cannot tell you.

## License

Apache License 2.0. See `LICENSE`.
