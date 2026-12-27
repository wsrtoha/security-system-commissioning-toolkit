"""The frozen acceptance oracle: its exact bytes, every case through the real command, and proof that a miss fails."""
import hashlib
import json
import unittest
import zlib

from support import ROOT, run_cli

SHA256 = "897c6923a30e2391872e089c6b2b96c2b6ff01e525cb50a126c82c0aebea3682"
ORACLE = ROOT / "tests" / "oracle" / "acceptance-oracle-v1.0.json"
# Only the new row fields live in the supplement, in the original output order.
EXTRA = ORACLE.with_name("report-fields-v0.2.json")
FIELDS = ('retest_failures',)


def matches(case, answer):
    return answer == (case["exit"], case["stdout"].encode("ascii"), case["stderr"].encode("ascii"))


class Oracle(unittest.TestCase):
    def setUp(self):
        self.cases = json.loads(ORACLE.read_bytes())["cases"]
        data = EXTRA.read_bytes()
        self.assertEqual(zlib.crc32(data), 815256230)
        fields = json.loads(data)
        for case in self.cases:
            if case["exit"] == 2:
                continue
            expected = json.loads(case["stdout"])
            for row, values in zip(expected["items"], fields.pop(case["id"]), strict=True):
                self.assertTrue(row.keys().isdisjoint(FIELDS))
                row.update(zip(FIELDS, values, strict=True))
            case["stdout"] = json.dumps(expected, sort_keys=True, separators=(",", ":")) + "\n"
        self.assertEqual(fields, {})

    def test_the_oracle_is_the_frozen_file(self):
        self.assertEqual(hashlib.sha256(ORACLE.read_bytes()).hexdigest(), SHA256)
        self.assertEqual([c["id"] for c in self.cases], ["C%03d" % n for n in range(1, 126)])

    def test_every_case_matches_exit_stdout_and_stderr(self):
        for case in self.cases:
            with self.subTest(case["id"]):
                answer = run_cli(bytes(case["stdin_bytes"]), case["argv"])
                self.assertTrue(matches(case, answer), answer)

    def test_a_wrong_exit_output_or_error_text_is_rejected(self):
        case = self.cases[0]
        code, out, err = good = run_cli(bytes(case["stdin_bytes"]), case["argv"])
        self.assertTrue(matches(case, good))
        for wrong in ((0, out, err), (code, out[:-1], err), (code, out + b"\n", err), (code, out[:-1] + b"\r\n", err),
                      (code, out.replace(b"D01", b"D02"), err), (code, out, b"\n")):
            self.assertFalse(matches(case, wrong), wrong)


if __name__ == "__main__":
    unittest.main()
