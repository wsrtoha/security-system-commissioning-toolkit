"""All 1296 four-day histories and all 32 same-day subsets in four states, against literal tables."""
import itertools
import random
import unittest

from support import commission, events, outcome, packet

EVENTS = ("", "SITE PASS", "SITE FAIL", "FIX REPORTED", "RETEST PASS", "RETEST FAIL")
# One row per state at the start of a day, one column per entry of EVENTS.
# S is SITE_REQUIRED, O is OPEN, R is RETEST_REQUIRED and Y is READY_FOR_REVIEW.
TABLE = {
    "S": "S Y O S S O",
    "O": "O O O R O O",
    "R": "R R O R Y O",
    "Y": "Y Y O Y Y O",
}
NAMES = {"S": "SITE_REQUIRED", "O": "OPEN", "R": "RETEST_REQUIRED", "Y": "READY_FOR_REVIEW"}
# Records that put an item into each state before day 5.
REACH = {"S": "0 FACTORY PASS", "O": "0 FACTORY PASS, 1 SITE FAIL", "R": "0 FACTORY PASS, 1 SITE FAIL, 2 FIX REPORTED",
         "Y": "0 FACTORY PASS, 1 SITE PASS"}
# The same-day sets that are not contradictory, by first letters: SP and SF are site results, F is a repair report,
# RP and RF are retest results. Columns are the states S, O, R and Y at the start of the day.
SAME_DAY = {
    "": "S O R Y",
    "SP": "Y O R Y",
    "SF": "O O O O",
    "F": "S R R Y",
    "RP": "S O Y Y",
    "RF": "O O O O",
    "SP F": "Y R R Y",
    "SF F": "O O O O",
    "F RP": "S R R Y",
    "F RF": "O O O O",
}
SHORT = {"SP": "SITE PASS", "SF": "SITE FAIL", "F": "FIX REPORTED", "RP": "RETEST PASS", "RF": "RETEST FAIL"}


def text(days):
    return ", ".join("%d %s" % (day, name) for day, name in days if name)


class Histories(unittest.TestCase):
    def test_all_1296_histories_of_four_days(self):
        count, seen = 0, set()
        for history in itertools.product(EVENTS, repeat=4):
            state = "S"
            for name in history:
                state = TABLE[state].split()[EVENTS.index(name)]
            records = text([(0, "FACTORY PASS"), *enumerate(history, 1)])
            self.assertEqual(outcome(records), (NAMES[state], history.count("SITE FAIL")), records)
            seen.add(state)
            count += 1
        self.assertEqual((count, seen), (1296, set(NAMES)))

    def test_reversed_and_repeated_records_change_nothing(self):
        for history in itertools.product(EVENTS, repeat=4):
            records = events(text([(0, "FACTORY PASS"), *enumerate(history, 1)]))
            first, second = (commission.analyze(packet(events=value)) for value in (records, records[::-1] * 3))
            self.assertEqual(first, second)

    def test_all_32_same_day_subsets_in_each_of_four_states(self):
        conflicts = count = 0
        for size in range(6):
            for chosen in itertools.combinations(SHORT, size):
                for column, start in enumerate("SORY"):
                    records = ", ".join([REACH[start]] + ["5 " + SHORT[name] for name in chosen])
                    failures = (start in "OR") + ("SF" in chosen)
                    row = SAME_DAY.get(" ".join(chosen))
                    expected = NAMES[row.split()[column]] if row else "CONFLICT"
                    self.assertEqual(outcome(records), (expected, failures), records)
                    conflicts += row is None
                    count += 1
        self.assertEqual((count, conflicts), (128, 88))


class BeforeTheFactoryPass(unittest.TestCase):
    def check(self, records, state, failures):
        self.assertEqual(outcome(records), (state, failures), records)

    def test_no_factory_result_blocks_all_credit_and_keeps_the_count(self):
        self.check("", "FACTORY_REQUIRED", 0)
        self.check("1 SITE PASS", "FACTORY_REQUIRED", 0)
        self.check("1 SITE FAIL, 2 FIX REPORTED, 3 RETEST PASS, 4 SITE FAIL", "FACTORY_REQUIRED", 2)

    def test_a_failed_factory_test_blocks_all_credit_and_keeps_the_count(self):
        self.check("1 FACTORY FAIL", "FACTORY_FAILED", 0)
        self.check("1 FACTORY FAIL, 2 SITE PASS", "FACTORY_FAILED", 0)
        self.check("1 FACTORY FAIL, 2 SITE FAIL, 3 FIX REPORTED, 4 RETEST PASS", "FACTORY_FAILED", 1)

    def test_a_failure_on_or_before_the_factory_day_opens_the_issue(self):
        for failure, count in (("SITE FAIL", 1), ("RETEST FAIL", 0)):
            for day in (0, 3):
                self.check("%d %s, 3 FACTORY PASS" % (day, failure), "OPEN", count)
                self.check("%d %s, 3 FACTORY PASS, 5 SITE PASS" % (day, failure), "OPEN", count)
                self.check("%d %s, 3 FACTORY PASS, 5 FIX REPORTED" % (day, failure), "RETEST_REQUIRED", count)
                self.check("%d %s, 3 FACTORY PASS, 5 FIX REPORTED, 6 RETEST PASS" % (day, failure),
                           "READY_FOR_REVIEW", count)

    def test_a_repair_or_pass_on_or_before_the_factory_day_earns_nothing(self):
        for day in (2, 3):
            self.check("1 SITE FAIL, %d FIX REPORTED, 3 FACTORY PASS, 5 RETEST PASS" % day, "OPEN", 1)
            self.check("%d SITE PASS, 3 FACTORY PASS" % day, "SITE_REQUIRED", 0)
            self.check("%d FIX REPORTED, 3 FACTORY PASS, 5 RETEST PASS" % day, "SITE_REQUIRED", 0)

    def test_repeated_early_failures_are_counted_by_day(self):
        self.check("0 SITE FAIL, 1 SITE FAIL, 1 SITE FAIL, 2 SITE FAIL, 4 FACTORY PASS", "OPEN", 3)


class Conflicts(unittest.TestCase):
    def test_a_contradiction_on_any_day_outranks_everything(self):
        for pair in ("SITE PASS|SITE FAIL", "RETEST PASS|RETEST FAIL", "SITE PASS|RETEST PASS", "SITE FAIL|RETEST FAIL",
                     "SITE PASS|RETEST FAIL", "SITE FAIL|RETEST PASS"):
            for day in (0, 3, 5):
                both = ", ".join("%d %s" % (day, name) for name in pair.split("|"))
                for factory in ("", ", 3 FACTORY PASS", ", 3 FACTORY FAIL"):
                    records = both + factory + ", 7 SITE FAIL, 8 FIX REPORTED, 9 RETEST PASS"
                    self.assertEqual(outcome(records), ("CONFLICT", 1 + ("SITE FAIL" in pair)), records)

    def test_factory_results_that_disagree_are_a_conflict(self):
        self.assertEqual(outcome("1 FACTORY PASS, 1 FACTORY FAIL, 5 SITE PASS"), ("CONFLICT", 0))

    def test_a_factory_result_beside_a_site_result_is_no_conflict(self):
        self.assertEqual(outcome("1 FACTORY PASS, 1 SITE FAIL"), ("OPEN", 1))
        self.assertEqual(outcome("1 FACTORY FAIL, 1 SITE PASS"), ("FACTORY_FAILED", 0))
        self.assertEqual(outcome("1 FACTORY PASS, 1 FIX REPORTED"), ("SITE_REQUIRED", 0))


class Cycles(unittest.TestCase):
    def test_a_second_cycle_needs_its_own_repair_and_retest(self):
        first = "0 FACTORY PASS, 1 SITE FAIL, 2 FIX REPORTED, 3 RETEST PASS, "
        for more, state in (("4 SITE FAIL", "OPEN"), ("4 RETEST FAIL", "OPEN"), ("4 SITE FAIL, 5 RETEST PASS", "OPEN"),
                            ("4 SITE FAIL, 5 FIX REPORTED", "RETEST_REQUIRED"),
                            ("4 SITE FAIL, 5 FIX REPORTED, 6 RETEST PASS", "READY_FOR_REVIEW")):
            self.assertEqual(outcome(first + more)[0], state, more)

    def test_random_histories_match_a_second_implementation(self):
        pick, states = random.Random(22), set()
        names = [*SHORT.values()]
        for _ in range(4000):
            days = {day: {pick.choice(names) for _ in range(pick.choice((1, 1, 1, 2)))}
                    for day in pick.sample(range(12), pick.randint(0, 7))}
            factory, result = pick.randint(0, 6), pick.choice(("PASS",) * 6 + ("FAIL", None))
            records = [(day, name) for day, found in days.items() for name in found]
            expected = second_opinion(days, factory, result)
            if result:
                records.append((factory, "FACTORY " + result))
            pick.shuffle(records)
            self.assertEqual(outcome(text(records)), expected, records)
            states.add(expected[0])
        self.assertEqual(states, set(commission.NEXT))


def second_opinion(days, factory, result):
    """The policy written again as a search backward from the last failure, without the module under test."""
    failures = sum("SITE FAIL" in found for found in days.values())
    for found in days.values():
        tests = {name.split()[0] for name in found if name != "FIX REPORTED"}
        if len(tests) == 2 or {"SITE PASS", "SITE FAIL"} <= found or {"RETEST PASS", "RETEST FAIL"} <= found:
            return "CONFLICT", failures
    if result != "PASS":
        return ("FACTORY_FAILED" if result else "FACTORY_REQUIRED"), failures
    bad = [day for day, found in days.items() if found & {"SITE FAIL", "RETEST FAIL"}]
    if not bad:
        passed = any("SITE PASS" in found and day > factory for day, found in days.items())
        return ("READY_FOR_REVIEW" if passed else "SITE_REQUIRED"), failures
    credit_from = max(factory, *bad)
    fixes = [day for day, found in days.items() if "FIX REPORTED" in found and day > credit_from]
    if not fixes:
        return "OPEN", failures
    for day in sorted(days):
        # A retest closes the issue when some repair came on an earlier day and none was reported that day.
        if day > min(fixes) and day not in fixes and "RETEST PASS" in days[day]:
            return "READY_FOR_REVIEW", failures
    return "RETEST_REQUIRED", failures


if __name__ == "__main__":
    unittest.main()
