"""Documents, diagram, examples and version agree with the code, and the workflow keeps its limits."""
import ast
import json
import re
import subprocess
import unittest
import zlib

from support import ROOT, commission, run_cli


def read(path):
    return (ROOT / path).read_text(encoding="utf-8")


class Documents(unittest.TestCase):
    def test_the_readme_diagram_is_the_component_file(self):
        blocks = re.findall(r"```mermaid\n(.*?)```", read("README.md"), re.S)
        self.assertEqual(blocks, [read("architecture/components.mmd")])

    def test_the_quick_start_output_and_the_exit_codes_named_beside_it(self):
        expected = {"punch-list": 1, "recovery": 0, "early-failure": 1}
        self.assertEqual({p.stem for p in (ROOT / "examples").iterdir()}, set(expected))
        for name, code in expected.items():
            got = run_cli((ROOT / "examples" / (name + ".json")).read_bytes())
            self.assertEqual((got[0], got[2]), (code, b""))
            if name == "punch-list":
                self.assertIn("Output, exit code %d:\n\n```\n%s```" % (code, got[1].decode("ascii")), read("README.md"))

    def test_the_worked_case_table_matches_the_packet_and_its_report(self):
        data = (ROOT / "examples" / "punch-list.json").read_bytes()
        names = {("FACTORY", "PASS"): "factory pass", ("SITE", "PASS"): "site pass", ("SITE", "FAIL"): "site fail",
                 ("FIX", "REPORTED"): "repair", ("RETEST", "PASS"): "retest pass"}
        for row in json.loads(run_cli(data)[1])["items"]:
            records = ", ".join("%s day %d" % (names[e["event"], e["result"]], e["day"])
                                for e in json.loads(data)["events"] if e["device"] == row["device"])
            self.assertIn("| %s %s | %s | %s | %s | %d | %d | %s |\n" % (
                row["device"], row["check"], row["issue"], records, row["state"], row["site_failures"],
                row["retest_failures"], row["next"]),
                read("README.md"))

    def test_the_readme_state_table_matches_the_code(self):
        rows = re.findall(r"^\| ([A-Z_]+) \| [^|]+ \| ([A-Z_]+) \|$",
                          read("README.md").split("## States")[1].split("The first three")[0], re.M)
        self.assertEqual(rows, list(commission.NEXT.items()))

    def test_the_readme_transition_table_matches_the_code(self):
        table = read("README.md").split("| State at the start of the day |")[1].split("## Why")[0]
        rows = re.findall(r"^\| ([A-Z_]+) \| (\S+) \| (\S+) \| (\S+) \| (\S+) \|$", table, re.M)
        self.assertEqual([row[0] for row in rows], ["SITE_REQUIRED", "OPEN", "RETEST_REQUIRED", "READY_FOR_REVIEW"])
        columns = ([("SITE", "FAIL"), ("RETEST", "FAIL")], [("FIX", "REPORTED")], [("SITE", "PASS")], [("RETEST", "PASS")])
        for state, *cells in rows:
            for cell, records in zip(cells, columns):
                for record in records:
                    self.assertEqual(commission.advance(state, {record}), state if cell == "-" else cell, (state, record))

    def test_the_readme_link_table_matches_the_code(self):
        table = read("README.md").split("| `event` | `result` | `link` |")[1].split("An item has")[0]
        stated = {(event, result): link != "`NONE`" for event, results, link in
                  re.findall(r"^\| `([A-Z]+)` \| ([^|]+) \| ([^|]+) \|$", table, re.M)
                  for result in re.findall(r"[A-Z]+", results)}
        self.assertEqual(stated, commission.LINKED)

    def test_the_readme_input_and_exit_tables_are_exact(self):
        for line in ("| `version` | 1 |", "| `revision` | 1 to 99 |", "| item and event `device` | `D01` to `D99` |",
                     "| item and event `check` | `CONTACT`, `VIDEO` or `CALL` |",
                     "| item `issue` | `I01` to `I99`, used by one item only |",
                     "| event `revision` | the packet revision |", "| event `day` | 0 to 3650 |",
                     "| 0 | the report, with READY_FOR_REVIEW for every item |", "| 1 | the report, with HOLD |",
                     '| 2 | `{"error":"INVALID"}`, or `{"error":"USAGE"}` if any argument was given |',
                     '| 3 | `{"error":"IO_ERROR"}` if standard input failed. If standard output failed, do not rely on any output |',
                     "| 130 | interrupted by Ctrl-C. Do not rely on any output |"):
            self.assertIn(line + "\n", read("README.md"))

    def test_the_readme_counts_match_the_files(self):
        self.assertEqual(len(json.loads(read("demo/scenarios.json"))), 23)
        self.assertIn("\nTwenty-three scenarios run", read("README.md"))
        cases = json.loads(read("tests/oracle/acceptance-oracle-v1.0.json"))["cases"]
        self.assertIn("runs %d frozen acceptance cases" % len(cases), read("README.md"))

    def test_the_readme_same_day_rules_are_stated(self):
        for line in ("- A failure takes priority over a repair report on the same day.",
                     "- A retest on the day of a repair report cannot confirm that repair.",
                     "- PASS and FAIL of the same test on one day are a conflict. So are a site test and a retest of one "
                     "item on one day."):
            self.assertIn(line + "\n", read("README.md"))

    def test_the_examples_are_the_scenarios_of_the_same_name(self):
        inputs = {s["id"]: s["input"] for s in json.loads(read("demo/scenarios.json"))}
        for path in (ROOT / "examples").iterdir():
            self.assertEqual(json.loads(path.read_text(encoding="utf-8")), inputs[path.stem])

    def test_the_early_failure_example_is_the_documented_story(self):
        data = (ROOT / "examples" / "early-failure.json").read_bytes()
        self.assertEqual([(e["day"], e["event"], e["result"]) for e in json.loads(data)["events"]],
                         [(1, "SITE", "FAIL"), (3, "FACTORY", "PASS"), (5, "SITE", "PASS")])
        self.assertEqual(json.loads(run_cli(data)[1])["items"][0]["state"], "OPEN")

    def test_the_version_is_the_same_everywhere(self):
        self.assertEqual(commission.VERSION, "0.2.0")
        self.assertIn("Version 0.2.0.", read("README.md"))
        self.assertIn("version 0.2.0", read("docs/known-limitations.md"))

    def test_the_documented_limits_match_the_code(self):
        table = dict(re.findall(r"^\| ([^|]+) \| (\d+) \|$", read("docs/assumptions.md"), re.M))
        self.assertEqual(table, {"Items per packet": str(commission.MAX_ITEMS),
                                 "Records per packet": str(commission.MAX_EVENTS)})
        self.assertIn("| `items` | 1 to %d objects |" % commission.MAX_ITEMS, read("README.md"))
        self.assertIn("| `events` | 0 to %d objects," % commission.MAX_EVENTS, read("README.md"))
        self.assertIn("at most %d bytes" % commission.MAX_BYTES, read("README.md"))
        self.assertIn("at most %d bytes" % (commission.MAX_BYTES + 1), read("SECURITY.md"))

    def test_the_demo_guide_lists_every_scenario_with_its_exit(self):
        listed = re.findall(r"^\| ([a-z-]+) \| [^|]+ \| (\d) \|$", read("docs/demo-guide.md"), re.M)
        scenarios = json.loads(read("demo/scenarios.json"))
        self.assertEqual(listed, [(s["id"], str(s["expect_exit"])) for s in scenarios])

    def test_relative_links_and_the_requirements_map_resolve(self):
        for path in [ROOT / "README.md", ROOT / "SECURITY.md", *(ROOT / "docs").glob("*.md")]:
            for link in re.findall(r"\]\(([^)#]+)\)", path.read_text(encoding="utf-8")):
                self.assertTrue((path.parent / link).is_file(), (path.name, link))
        defined = set()
        for path in (ROOT / "tests").glob("test_*.py"):
            tree = ast.parse(path.read_text(encoding="utf-8"))
            defined |= {n.name for n in ast.walk(tree) if isinstance(n, ast.FunctionDef) and n.name.startswith("test_")}
        text = read("docs/requirements-to-tests.md")
        self.assertEqual(set(re.findall(r"`(test_\w+)`", text)), defined)
        self.assertIn("%d test methods" % len(defined), text)

    def test_the_license_and_scanners_have_their_original_bytes(self):
        # A checksum that catches an accidental edit. It is no protection against a deliberate one.
        for path, expected in (("LICENSE", (11358, 2263004340)),
                               ("tests/credential_gate.py", (10734, 3849661914)),
                               ("tests/privacy_scan.py", (30111, 2507239988))):
            data = (ROOT / path).read_bytes()
            self.assertEqual((len(data), zlib.crc32(data)), expected, path)

    def test_the_scanner_scripts_are_tracked_as_executable(self):
        listed = subprocess.run(["git", "ls-files", "-s", "LICENSE", "tests/credential_gate.py", "tests/privacy_scan.py"],
                                cwd=ROOT, capture_output=True, text=True, timeout=60)
        if listed.returncode or not listed.stdout:
            self.skipTest("this copy is not a Git checkout")
        self.assertEqual([line.split()[0] for line in listed.stdout.splitlines()], ["100644", "100755", "100755"])

    def test_the_workflow_is_read_only_and_pinned(self):
        text = read(".github/workflows/ci.yml")
        self.assertIn("permissions:\n  contents: read\n", text)
        self.assertNotIn("write", re.sub(r"#.*", "", text))
        uses = re.findall(r"uses: (\S+)", text)
        self.assertEqual(len(uses), 7)
        for action in uses:
            self.assertRegex(action, r"^actions/[a-z-]+@[0-9a-f]{40}$")
        self.assertEqual(text.count("persist-credentials: false"), text.count("actions/checkout@"))
        for line in ("python -B -W always::ResourceWarning -m unittest discover -s tests -v 2>&1 | tee unit.log",
                     'test "${PIPESTATUS[0]}" -eq 0', 'if grep -q "ResourceWarning" unit.log; then', "exit 1; fi",
                     "          name: demo-results\n", "for run in demo-results demo-repeat; do",
                     'diff -u demo/results/results.json "${{ runner.temp }}/${run}/results.json"',
                     'diff -u demo/results/summary.md "${{ runner.temp }}/${run}/summary.md"',
                     "sha256sum results.json summary.md provenance.txt > SHA256SUMS.txt",
                     "python3 tests/credential_gate.py --self-test", "python3 tests/credential_gate.py --unfiltered",
                     'for mode in "" "--unfiltered"; do', "run: python tests/privacy_scan.py --self-test",
                     "on:\n  push:\n  pull_request:\n", 'os: ubuntu-24.04\n            python-version: "3.11"',
                     'os: ubuntu-24.04\n            python-version: "3.13"',
                     'os: windows-2025\n            python-version: "3.12"', "detect-secrets==1.5.0",
                     "printf 'contact: someone%sexample.org\\n' '@' >> README.md", "if: runner.os == 'Linux'",
                     'echo "commit: ${GITHUB_SHA}"', 'echo "run: ${GITHUB_RUN_ID} attempt ${GITHUB_RUN_ATTEMPT}"',
                     'echo "python: $(python3 --version)"', 'echo "runner image: ${ImageOS:-unknown}',
                     "path: ${{ runner.temp }}/demo-results"):
            self.assertIn(line, text)


if __name__ == "__main__":
    unittest.main()
