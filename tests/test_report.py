"""Two items in all 49 state pairs, order, isolation, the overall decision and what the report cannot see."""
import copy
import itertools
import json
import random
import unittest

from support import commission, encode, events, item, packet, report, run_cli

# For each state: records that lead to it, its site failures and its next action.
CASES = {
    "CONFLICT": ("1 FACTORY PASS, 5 SITE PASS, 5 SITE FAIL", 1, "RECONCILE"),
    "FACTORY_REQUIRED": ("5 SITE FAIL, 6 SITE FAIL", 2, "FACTORY_TEST"),
    "FACTORY_FAILED": ("1 FACTORY FAIL", 0, "NEW_REVISION"),
    "SITE_REQUIRED": ("1 FACTORY PASS", 0, "SITE_TEST"),
    "OPEN": ("1 FACTORY PASS, 5 SITE FAIL, 6 SITE FAIL, 7 SITE FAIL", 3, "REPORT_FIX"),
    "RETEST_REQUIRED": ("1 FACTORY PASS, 5 SITE FAIL, 6 FIX REPORTED", 1, "LINKED_RETEST"),
    "READY_FOR_REVIEW": ("1 FACTORY PASS, 5 SITE FAIL, 6 FIX REPORTED, 7 RETEST PASS", 1, "HUMAN_REVIEW"),
}


def expected_row(pair, state):
    device, check, issue = pair
    return {"device": device, "check": check, "issue": issue, "state": state, "site_failures": CASES[state][1],
            "retest_failures": 0, "next": CASES[state][2]}


class Pairs(unittest.TestCase):
    def cross(self, first, second):
        ready = 0
        for left, right in itertools.product(CASES, repeat=2):
            records = events(CASES[left][0], *first) + events(CASES[right][0], *second)
            value = packet(items=[item(*second), item(*first)], events=records[::-1])
            got = report(value)
            both = left == right == "READY_FOR_REVIEW"
            self.assertEqual(got, {"revision": 2, "decision": "READY_FOR_REVIEW" if both else "HOLD",
                                   "items": [expected_row(first, left), expected_row(second, right)]})
            ready += both
        self.assertEqual(ready, 1)

    def test_49_state_pairs_on_two_devices(self):
        self.cross(("D01", "VIDEO", "I07"), ("D02", "VIDEO", "I03"))

    def test_49_state_pairs_of_two_checks_on_one_device(self):
        self.cross(("D01", "CALL", "I07"), ("D01", "VIDEO", "I03"))


class Report(unittest.TestCase):
    def test_rows_are_sorted_by_device_then_check(self):
        items = [item("D10", "CALL", "I01"), item("D02", "VIDEO", "I02"), item("D02", "CALL", "I03"),
                 item("D02", "CONTACT", "I04"), item("D01", "VIDEO", "I05")]
        for order in itertools.permutations(items):
            got = report(packet(items=list(order), events=[]))
            self.assertEqual([row["issue"] for row in got["items"]], ["I05", "I03", "I04", "I02", "I01"])

    def test_another_items_evidence_never_closes_an_issue(self):
        own = events("1 FACTORY PASS, 5 SITE FAIL, 6 FIX REPORTED")
        for other in (("D02", "CONTACT", "I02"), ("D01", "VIDEO", "I02")):
            more = events("1 FACTORY PASS, 5 SITE FAIL, 6 FIX REPORTED, 7 RETEST PASS, 8 SITE PASS", *other)
            got = report(packet(items=[item(), item(*other)], events=own + more))
            self.assertEqual([row["state"] for row in got["items"]], ["RETEST_REQUIRED", "READY_FOR_REVIEW"])

    def test_one_unfinished_item_of_twelve_holds_the_packet(self):
        items = [item("D%02d" % n, "CALL", "I%02d" % n) for n in range(1, 13)]
        records = [r for i in items for r in events("1 FACTORY PASS, 2 SITE PASS", **i)]
        self.assertEqual(report(packet(items=items, events=records))["decision"], "READY_FOR_REVIEW")
        for n in range(12):
            fewer = [r for r in records if r["device"] != items[n]["device"] or r["event"] != "SITE"]
            got = report(packet(items=items, events=fewer))
            self.assertEqual((got["decision"], got["items"][n]["next"]), ("HOLD", "SITE_TEST"))

    def test_omitted_records_and_items_cannot_be_detected(self):
        told = events("1 FACTORY PASS, 5 SITE PASS, 8 SITE FAIL")
        self.assertEqual(report(packet(events=told))["decision"], "HOLD")
        self.assertEqual(report(packet(events=told[:-1]))["decision"], "READY_FOR_REVIEW")
        done = events("1 FACTORY PASS, 5 SITE PASS")
        self.assertEqual(report(packet(items=[item(), item("D02", "CALL", "I02")], events=done))["decision"], "HOLD")
        self.assertEqual(report(packet(events=done))["decision"], "READY_FOR_REVIEW")

    def test_the_report_has_exactly_the_specified_fields(self):
        got = report(packet())
        self.assertEqual(set(got), {"revision", "decision", "items"})
        self.assertEqual({tuple(sorted(row)) for row in got["items"]},
                         {("check", "device", "issue", "next", "retest_failures", "site_failures", "state")})

    def test_order_does_not_change_the_bytes_and_the_input_is_unchanged(self):
        pick = random.Random(4)
        pairs = (("D01", "CALL", "I09"), ("D01", "VIDEO", "I02"), ("D03", "CONTACT", "I05"))
        value = packet(items=[item(*pair) for pair in pairs], events=[
            r for pair, state in zip(pairs, ("OPEN", "READY_FOR_REVIEW", "CONFLICT")) for r in events(CASES[state][0], *pair)])
        answer = commission.evaluate(encode(value))
        self.assertEqual(run_cli(encode(value))[:2], answer)
        for _ in range(100):
            pick.shuffle(value["items"])
            pick.shuffle(value["events"])
            value = dict(pick.sample(sorted(value.items()), len(value)))
            before = copy.deepcopy(value)
            commission.analyze(value)
            self.assertEqual(value, before)
            self.assertEqual(commission.evaluate(json.dumps(value, indent=1).encode()), answer)

    def test_only_ready_for_review_exits_0(self):
        for state, (records, _, _) in CASES.items():
            code, out, _ = run_cli(encode(packet(events=events(records))))
            self.assertEqual(code, 0 if state == "READY_FOR_REVIEW" else 1, state)
            self.assertEqual(json.loads(out)["decision"], state if code == 0 else "HOLD")


if __name__ == "__main__":
    unittest.main()
