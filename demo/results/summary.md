# Demonstration results

Each scenario ran the real command once. PASS means the answer matched the expected one.

## A mixed handoff

Scenario `punch-list`: exit 1, PASS.

Two of four items are ready. The D04 camera passed its retest on day 8, and that says nothing about the D02 camera. The help point failed again on day 10, after its retest had passed.

Decision: HOLD.

| Device | Check | Issue | State | Site failures | Retest failures | Next |
|---|---|---|---|---|---|---|
| D01 | CONTACT | I01 | READY_FOR_REVIEW | 0 | 0 | HUMAN_REVIEW |
| D02 | VIDEO | I02 | RETEST_REQUIRED | 1 | 0 | LINKED_RETEST |
| D03 | CALL | I03 | OPEN | 2 | 0 | REPORT_FIX |
| D04 | VIDEO | I04 | READY_FOR_REVIEW | 1 | 0 | HUMAN_REVIEW |

## The same list after the missing evidence

Scenario `punch-list-complete`: exit 0, PASS.

The D02 camera passed its own retest on day 11. The help point got a new repair report on day 11 and passed a retest on day 12.

Decision: READY_FOR_REVIEW.

| Device | Check | Issue | State | Site failures | Retest failures | Next |
|---|---|---|---|---|---|---|
| D01 | CONTACT | I01 | READY_FOR_REVIEW | 0 | 0 | HUMAN_REVIEW |
| D02 | VIDEO | I02 | READY_FOR_REVIEW | 1 | 0 | HUMAN_REVIEW |
| D03 | CALL | I03 | READY_FOR_REVIEW | 2 | 0 | HUMAN_REVIEW |
| D04 | VIDEO | I04 | READY_FOR_REVIEW | 1 | 0 | HUMAN_REVIEW |

## A site pass without a factory test

Scenario `no-factory`: exit 1, PASS.

The site test passed on day 5. No factory result exists, so it earns no credit.

Decision: HOLD.

| Device | Check | Issue | State | Site failures | Retest failures | Next |
|---|---|---|---|---|---|---|
| D01 | CONTACT | I01 | FACTORY_REQUIRED | 0 | 0 | FACTORY_TEST |

## A failed factory test

Scenario `factory-failed`: exit 1, PASS.

A new factory session needs a new revision and a complete new packet.

Decision: HOLD.

| Device | Check | Issue | State | Site failures | Retest failures | Next |
|---|---|---|---|---|---|---|
| D01 | CONTACT | I01 | FACTORY_FAILED | 0 | 0 | NEW_REVISION |

## A factory pass alone

Scenario `no-site`: exit 1, PASS.

Nobody has tested the contact on site yet.

Decision: HOLD.

| Device | Check | Issue | State | Site failures | Retest failures | Next |
|---|---|---|---|---|---|---|
| D01 | CONTACT | I01 | SITE_REQUIRED | 0 | 0 | SITE_TEST |

## Factory and site on one day

Scenario `same-day-site`: exit 1, PASS.

Records of one day have no order. A site pass earns credit only on a later day than the factory pass.

Decision: HOLD.

| Device | Check | Issue | State | Site failures | Retest failures | Next |
|---|---|---|---|---|---|---|
| D01 | CONTACT | I01 | SITE_REQUIRED | 0 | 0 | SITE_TEST |

## A repair report is not proof

Scenario `reported-fix`: exit 1, PASS.

Somebody reported a repair on day 7. The linked retest is still missing.

Decision: HOLD.

| Device | Check | Issue | State | Site failures | Retest failures | Next |
|---|---|---|---|---|---|---|
| D02 | VIDEO | I02 | RETEST_REQUIRED | 1 | 0 | LINKED_RETEST |

## A retest on the day of the repair

Scenario `same-day-retest`: exit 1, PASS.

The retest may have run before the repair, so it does not confirm it.

Decision: HOLD.

| Device | Check | Issue | State | Site failures | Retest failures | Next |
|---|---|---|---|---|---|---|
| D02 | VIDEO | I02 | RETEST_REQUIRED | 1 | 0 | LINKED_RETEST |

## A site pass after a repair

Scenario `ordinary-site-pass`: exit 1, PASS.

An ordinary site test carries no issue number and cannot close the issue.

Decision: HOLD.

| Device | Check | Issue | State | Site failures | Retest failures | Next |
|---|---|---|---|---|---|---|
| D02 | VIDEO | I02 | RETEST_REQUIRED | 1 | 0 | LINKED_RETEST |

## A failed retest

Scenario `failed-retest`: exit 1, PASS.

The repair did not hold, so the issue is open again and needs a new repair report.

Decision: HOLD.

| Device | Check | Issue | State | Site failures | Retest failures | Next |
|---|---|---|---|---|---|---|
| D02 | VIDEO | I02 | OPEN | 1 | 1 | REPORT_FIX |

## A linked recovery

Scenario `recovery`: exit 0, PASS.

The failure, the repair report and the passing retest fall on three different days, in that order.

Decision: READY_FOR_REVIEW.

| Device | Check | Issue | State | Site failures | Retest failures | Next |
|---|---|---|---|---|---|---|
| D02 | VIDEO | I02 | READY_FOR_REVIEW | 1 | 0 | HUMAN_REVIEW |

## A failure after the recovery

Scenario `recurrence`: exit 1, PASS.

The same issue number opens again. The earlier retest no longer counts.

Decision: HOLD.

| Device | Check | Issue | State | Site failures | Retest failures | Next |
|---|---|---|---|---|---|---|
| D02 | VIDEO | I02 | OPEN | 2 | 0 | REPORT_FIX |

## A failure before the factory pass

Scenario `early-failure`: exit 1, PASS.

The site test failed on day 1 and the factory pass came on day 3. The later site pass does not clear the failure.

Decision: HOLD.

| Device | Check | Issue | State | Site failures | Retest failures | Next |
|---|---|---|---|---|---|---|
| D01 | CONTACT | I01 | OPEN | 1 | 0 | REPORT_FIX |

## Pass and fail on one day

Scenario `conflict`: exit 1, PASS.

The site records of day 5 contradict each other. The later repair and retest do not hide that.

Decision: HOLD.

| Device | Check | Issue | State | Site failures | Retest failures | Next |
|---|---|---|---|---|---|---|
| D01 | CONTACT | I01 | CONFLICT | 1 | 0 | RECONCILE |

## Two checks on one device

Scenario `shared-device`: exit 1, PASS.

The contact passed and the video feed failed. Each check needs its own evidence.

Decision: HOLD.

| Device | Check | Issue | State | Site failures | Retest failures | Next |
|---|---|---|---|---|---|---|
| D01 | CONTACT | I01 | READY_FOR_REVIEW | 0 | 0 | HUMAN_REVIEW |
| D01 | VIDEO | I02 | OPEN | 1 | 0 | REPORT_FIX |

## A failure after a site pass

Scenario `late-failure`: exit 1, PASS.

The contact passed on day 5 and failed on day 8.

Decision: HOLD.

| Device | Check | Issue | State | Site failures | Retest failures | Next |
|---|---|---|---|---|---|---|
| D01 | CONTACT | I01 | OPEN | 1 | 0 | REPORT_FIX |

## The same contact without the failure record

Scenario `failure-omitted`: exit 0, PASS.

One record was deleted from the previous packet. The program cannot know that and reports the item as ready.

Decision: READY_FOR_REVIEW.

| Device | Check | Issue | State | Site failures | Retest failures | Next |
|---|---|---|---|---|---|---|
| D01 | CONTACT | I01 | READY_FOR_REVIEW | 0 | 0 | HUMAN_REVIEW |

## The mixed handoff without its two unfinished items

Scenario `items-omitted`: exit 0, PASS.

D02 and D03 were left out of the packet. Nothing in the report says so.

Decision: READY_FOR_REVIEW.

| Device | Check | Issue | State | Site failures | Retest failures | Next |
|---|---|---|---|---|---|---|
| D01 | CONTACT | I01 | READY_FOR_REVIEW | 0 | 0 | HUMAN_REVIEW |
| D04 | VIDEO | I04 | READY_FOR_REVIEW | 1 | 0 | HUMAN_REVIEW |

## A retest linked to another issue

Scenario `wrong-link`: exit 2, PASS.

The D02 retest names I04, the issue of the other camera. The whole packet is refused.

Output: `{"error": "INVALID"}`

## Text that is not complete JSON

Scenario `malformed`: exit 2, PASS.

The document stops in the middle.

Output: `{"error": "INVALID"}`

## A repair after a site pass

Scenario `repair-after-pass`: exit 1, PASS.

The camera passed on day 5. A repair on day 7 leaves the new work untested.

Decision: HOLD.

| Device | Check | Issue | State | Site failures | Retest failures | Next |
|---|---|---|---|---|---|---|
| D02 | VIDEO | I02 | RETEST_REQUIRED | 0 | 0 | LINKED_RETEST |

## Another repair after a successful retest

Scenario `repair-after-retest`: exit 1, PASS.

The retest on day 5 covers the first repair only. The work on day 7 needs its own later retest.

Decision: HOLD.

| Device | Check | Issue | State | Site failures | Retest failures | Next |
|---|---|---|---|---|---|---|
| D02 | VIDEO | I02 | RETEST_REQUIRED | 1 | 0 | LINKED_RETEST |

## Three failed retests

Scenario `failed-retests`: exit 1, PASS.

The same camera failed one site test and three retests on different days. The issue remains open.

Decision: HOLD.

| Device | Check | Issue | State | Site failures | Retest failures | Next |
|---|---|---|---|---|---|---|
| D02 | VIDEO | I02 | OPEN | 1 | 3 | REPORT_FIX |

## Totals

Scenarios: 23 PASS, 0 FAIL.

## Limits

- Every device, record and rule is invented.
- READY_FOR_REVIEW asks a person to look. It is not permission to commission equipment.
- The report trusts the packet. It cannot see a missing record or a missing item.
