"""Exact fields, types, bounds, identities, links, factory sessions and refusal of the whole packet."""
import copy
import itertools
import unittest

from support import CHECKS, INVALID, commission, encode, events, item, packet, run_cli

WRONG = [None, True, False, 1.5, "", "x", [], {}, ["PASS"], {"PASS": 1}]
PAIRS = (("D01", "CONTACT", "I01"), ("D01", "VIDEO", "I02"), ("D02", "CONTACT", "I03"))


def near(word):
    """Spellings that must not pass for the word: case, padding, lookalike letters and doubling."""
    return [word.lower(), word.title(), word + " ", " " + word, word + "\n", word + "\u0000", "\uff30" + word[1:],
            word + word]


def three_items(*records):
    """Two checks on one device and one of the same checks on another device."""
    return packet(items=[item(*pair) for pair in PAIRS], events=list(records))


class Schema(unittest.TestCase):
    def ok(self, value):
        commission.validate(value)

    def bad(self, value, note=None):
        with self.assertRaises(commission.Invalid, msg=note):
            commission.validate(value)

    def test_integers_at_and_past_their_bounds(self):
        self.ok(packet(version=1))
        for value in [0, 2, "1", 1.0, 10 ** 400, *WRONG]:
            self.bad(packet(version=value), repr(value)[:20])
        for value in (1, 99):
            self.ok(packet(revision=value, events=events("1 FACTORY PASS", revision=value)))
        for value in [0, 100, "2", 2.0, 10 ** 400, *WRONG]:
            self.bad(packet(revision=value, events=[]), repr(value)[:20])
        for value in (0, 3650):
            self.ok(packet(events=[dict(events("1 SITE PASS")[0], day=value)]))
        for value in [-1, 3651, "1", 1.0, 10 ** 400, *WRONG]:
            self.bad(packet(events=[dict(events("1 SITE PASS")[0], day=value)]), repr(value)[:20])

    def test_device_and_issue_numbers(self):
        for field, letter in (("device", "D"), ("issue", "I")):
            for text in ("01", "09", "10", "99"):
                self.ok(packet(items=[dict(item(), **{field: letter + text})], events=[]))
            for value in [letter + text for text in ("00", "1", "001", "100", "01 ", "01\n", "-1", "+1", "0\u0661",
                                                     "\uff10\uff11")] + [
                    letter.lower() + "01", "X01", " " + letter + "01", "NONE", 1, *WRONG]:
                self.bad(packet(items=[dict(item(), **{field: value})], events=[]), (field, repr(value)))

    def test_every_word_is_accepted_and_its_aliases_are_not(self):
        for check in CHECKS:
            self.ok(packet(items=[item(check=check)], events=events("1 FACTORY PASS", check=check)))
            for value in near(check):
                self.bad(packet(items=[item(check=value)], events=[]), value)
        for value in WRONG + ["AUDIO"]:
            self.bad(packet(items=[item(check=value)], events=[]), repr(value))
        good = events("1 SITE FAIL")[0]
        for field in ("event", "result", "link", "device", "check"):
            for value in {*near(good[field]), "OTHER"} - {good[field]}:
                self.bad(packet(events=[dict(good, **{field: value})]), (field, repr(value)))
            for value in WRONG:
                self.bad(packet(events=[dict(good, **{field: value})]), (field, repr(value)))

    def test_every_event_result_and_link_combination(self):
        allowed = {("FACTORY", "PASS", "NONE"), ("FACTORY", "FAIL", "NONE"), ("SITE", "PASS", "NONE"),
                   ("SITE", "FAIL", "I01"), ("FIX", "REPORTED", "I01"), ("RETEST", "PASS", "I01"),
                   ("RETEST", "FAIL", "I01")}
        accepted = set()
        for kind in itertools.product(("FACTORY", "SITE", "FIX", "RETEST"), ("PASS", "FAIL", "REPORTED"),
                                      ("NONE", "I01", "I02")):
            value = packet(events=[dict(events("1 SITE PASS")[0], **dict(zip(("event", "result", "link"), kind)))])
            try:
                commission.validate(value)
                accepted.add(kind)
            except commission.Invalid:
                pass
        self.assertEqual(accepted, allowed)

    def test_a_link_to_another_device_or_another_check_is_refused(self):
        for text in ("6 SITE FAIL", "6 FIX REPORTED", "6 RETEST PASS", "6 RETEST FAIL"):
            for own, other in itertools.product(PAIRS, repeat=2):
                value = three_items(*events(text, own[0], own[1], other[2]))
                (self.ok if own == other else self.bad)(value)

    def test_an_undeclared_pair_is_refused_even_when_device_and_check_exist(self):
        self.bad(three_items(*events("1 SITE PASS", "D02", "VIDEO")))
        self.bad(three_items(*events("1 SITE PASS", "D03", "CONTACT")))

    def test_items_are_distinct_pairs_with_distinct_issues(self):
        self.bad(packet(items=[item(), item()]))
        self.bad(packet(items=[item(), item(issue="I02")]))
        self.bad(packet(items=[item(), item(device="D02")]))
        self.bad(packet(items=[item(), item(check="VIDEO")]))
        self.ok(packet(items=[item(), item(check="VIDEO", issue="I02"), item(device="D02", issue="I03")]))

    def test_one_to_twelve_items(self):
        for count, check in ((0, self.bad), (1, self.ok), (12, self.ok), (13, self.bad)):
            check(packet(items=[item("D%02d" % n, "CALL", "I%02d" % n) for n in range(1, count + 1)], events=[]))

    def test_64_records_are_counted_before_duplicates_are_removed(self):
        same = events("1 SITE PASS")
        self.ok(packet(events=same * 64))
        self.bad(packet(events=same * 65))
        self.ok(packet(events=[]))

    def test_one_factory_day_per_item(self):
        self.ok(packet(events=events("1 FACTORY PASS, 1 FACTORY PASS")))
        self.ok(packet(events=events("1 FACTORY PASS, 1 FACTORY FAIL")))
        self.bad(packet(events=events("1 FACTORY PASS, 2 FACTORY PASS")))
        self.bad(packet(events=events("2 FACTORY FAIL, 1 FACTORY PASS")))
        self.ok(three_items(*events("1 FACTORY PASS", *PAIRS[0]), *events("2 FACTORY PASS", *PAIRS[1]),
                            *events("3 FACTORY PASS", *PAIRS[2])))

    def test_one_bad_record_anywhere_refuses_the_packet(self):
        good = events("1 FACTORY PASS, 5 SITE FAIL, 7 FIX REPORTED, 9 RETEST PASS")
        for changes in ({"revision": 1}, {"revision": 3}, {"day": 3651}, {"link": "I02"}, {"result": "OK"},
                        {"note": 1}, {"device": "D02"}):
            for position in range(len(good) + 1):
                late = dict(events("3000 SITE PASS")[0], **changes)
                value = packet(events=good[:position] + [late] + good[position:])
                self.bad(value, (changes, position))
            self.assertEqual(run_cli(encode(value)), (2, INVALID, b""))

    def test_containers_of_the_wrong_kind(self):
        for value in WRONG + [1]:
            self.bad(value)
            self.bad(packet(items=[value], events=[]))
            self.bad(packet(events=[value]))
            self.bad(packet(items=value, events=[]))
            if value != []:
                self.bad(packet(events=value))

    def test_missing_extra_and_misspelled_fields_at_every_level(self):
        for place in (lambda d: d, lambda d: d["items"][0], lambda d: d["events"][1]):
            for field in list(place(packet())):
                value = copy.deepcopy(packet())
                kept = place(value).pop(field)
                self.bad(value, field)
                place(value)[field.upper()] = kept
                self.bad(value, field)
            value = copy.deepcopy(packet())
            place(value)["note"] = 1
            self.bad(value)


if __name__ == "__main__":
    unittest.main()
