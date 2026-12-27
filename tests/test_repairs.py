"""A passing test covers only the work that preceded it."""
import json
import unittest

from support import encode, events, item, packet, report, run_cli


class Repairs(unittest.TestCase):
    def test_each_repair_after_a_pass_needs_a_later_linked_retest(self):
        for start in ("1 FACTORY PASS, 5 SITE PASS",
                      "1 FACTORY PASS, 2 SITE FAIL, 3 FIX REPORTED, 5 RETEST PASS"):
            for end in ("", ", 7 RETEST PASS", ", 8 SITE PASS", ", 8 RETEST PASS, 9 FIX REPORTED"):
                history = events(start + ", 7 FIX REPORTED" + end, check="VIDEO")
                value = packet(items=[item(check="VIDEO")], events=history[::-1])
                code, raw, err = run_cli(encode(value))
                result = json.loads(raw)
                row = result["items"][0]
                self.assertEqual((code, err, result["decision"]), (1, b"", "HOLD"))
                self.assertEqual((row["state"], row["next"]), ("RETEST_REQUIRED", "LINKED_RETEST"))
            recovered = packet(events=events(start + ", 7 FIX REPORTED, 8 RETEST PASS"))
            self.assertEqual(report(recovered)["decision"], "READY_FOR_REVIEW")

    def test_failure_counts_survive_recovery_and_duplicates(self):
        history = events("1 FACTORY PASS, 2 SITE FAIL, 3 FIX REPORTED, 4 RETEST FAIL, 5 RETEST FAIL, 6 RETEST FAIL")
        for more, state in (("", "OPEN"), ("7 FIX REPORTED, 8 RETEST PASS", "READY_FOR_REVIEW")):
            row = report(packet(events=history * 2 + events(more)))["items"][0]
            self.assertEqual((row["site_failures"], row["retest_failures"], row["state"]), (1, 3, state))

    def test_retest_counts_are_local_even_in_conflict(self):
        first = events("1 RETEST FAIL, 3 FACTORY PASS, 5 SITE FAIL, 5 RETEST FAIL")
        second = events("1 FACTORY PASS, 2 SITE PASS", check="VIDEO", issue="I02")
        result = report(packet(items=[item(), item(check="VIDEO", issue="I02")], events=first + second))
        a, b = result["items"]
        self.assertEqual((a["state"], a["site_failures"], a["retest_failures"]), ("CONFLICT", 1, 2))
        self.assertEqual((b["state"], b["retest_failures"]), ("READY_FOR_REVIEW", 0))

    def test_same_day_site_pass_cannot_confirm_a_repair(self):
        data = events("1 FACTORY PASS, 5 SITE PASS, 5 FIX REPORTED")
        self.assertEqual(report(packet(events=data))["items"][0]["state"], "RETEST_REQUIRED")
