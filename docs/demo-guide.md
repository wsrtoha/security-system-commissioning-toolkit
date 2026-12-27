# Demonstration guide

## Run it

From the repository root:

```
python3 -B demo/run_demo.py
python3 -B demo/run_demo.py --output demo-results
```

The second form also writes `results.json` and `summary.md` into a new directory. That path must not exist, contain `..` or pass through a symbolic link. Compare the files with the committed copies:

```
diff -u demo/results/results.json demo-results/results.json
diff -u demo/results/summary.md demo-results/summary.md
```

## Scenarios

| Scenario | What it shows | Exit |
|---|---|---|
| punch-list | a mixed handoff with two unfinished items | 1 |
| punch-list-complete | the same list after three more records | 0 |
| no-factory | a site pass without a factory result | 1 |
| factory-failed | a failed factory test blocks site credit | 1 |
| no-site | a factory pass and no site test | 1 |
| same-day-site | a site pass on the factory day earns nothing | 1 |
| reported-fix | a repair report without a retest | 1 |
| same-day-retest | a retest on the repair day does not confirm the repair | 1 |
| ordinary-site-pass | a site pass does not close an issue | 1 |
| failed-retest | a failed retest opens the issue again | 1 |
| recovery | failure, repair and linked retest on three days | 0 |
| recurrence | a new failure after the recovery | 1 |
| early-failure | a failure before the factory pass still counts | 1 |
| conflict | later good evidence does not hide a contradiction | 1 |
| shared-device | two checks on one device stay separate | 1 |
| late-failure | a failure after a site pass | 1 |
| failure-omitted | the same packet without the failure, which the program cannot detect | 0 |
| items-omitted | the punch list without its unfinished items, which the program cannot detect | 0 |
| wrong-link | a retest that names another item's issue | 2 |
| malformed | text that stops in the middle | 2 |
| repair-after-pass | a repair invalidates a prior site pass | 1 |
| repair-after-retest | new work needs fresh evidence after a successful retest | 1 |
| failed-retests | one site failure and three failed retests | 1 |

Inputs, explanations and expected answers are literal values in `demo/scenarios.json`. The runner never works out an expected answer.

## Read the result

PASS means that the exit code, the output bytes and the empty standard error all matched. Exit 1 or 2 from a scenario can therefore be a PASS. The runner itself exits 0 when every scenario passes and 1 when any fails.

If a write fails, or you press Ctrl-C while it writes, the runner removes the files it created. It leaves the directory in place when something else has written there. When several runs use the same new directory, the first to create it wins and the others exit 2. A killed run cannot clean up. Choose a parent directory that other users cannot change.
