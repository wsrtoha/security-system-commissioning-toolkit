"""Offline review of one synthetic commissioning punch list.

Usage: python3 -B commission.py < packet.json

One run reads one JSON document from standard input and writes one line of JSON to standard output. parse,
validate and analyze are pure functions: they take values, return new values and touch no file, network, clock or
environment. Only the functions below the "command" line read or write a stream.

Every rule in this file is invented for a lab. A report is not permission to commission equipment.

Exit: 0 every item is READY_FOR_REVIEW, 1 the decision is HOLD, 2 bad arguments or an invalid document,
3 a failed stream, 130 interrupted.
"""
import sys

try:
    import json
    import os
    import re
    import select
except KeyboardInterrupt:
    # Loading these takes most of the time before main() can handle Ctrl-C.
    sys.exit(130)

VERSION = "0.2.0"
MAX_BYTES = 16384
MAX_DEPTH = 6
MAX_ITEMS = 12
MAX_EVENTS = 64

CHECKS = ("CALL", "CONTACT", "VIDEO")
DEVICE = re.compile(r"D(?!00)[0-9]{2}")
ISSUE = re.compile(r"I(?!00)[0-9]{2}")

# Which results each event may carry, and whether its link names the issue of the pair or is NONE.
LINKED = {("FACTORY", "PASS"): False, ("FACTORY", "FAIL"): False, ("SITE", "PASS"): False, ("SITE", "FAIL"): True,
          ("FIX", "REPORTED"): True, ("RETEST", "PASS"): True, ("RETEST", "FAIL"): True}
TESTS = ("FACTORY", "SITE", "RETEST")

NEXT = {
    "CONFLICT": "RECONCILE",
    "FACTORY_REQUIRED": "FACTORY_TEST",
    "FACTORY_FAILED": "NEW_REVISION",
    "SITE_REQUIRED": "SITE_TEST",
    "OPEN": "REPORT_FIX",
    "RETEST_REQUIRED": "LINKED_RETEST",
    "READY_FOR_REVIEW": "HUMAN_REVIEW",
}


class Invalid(ValueError):
    """The document is refused as a whole."""


# ---------------------------------------------------------------- strict JSON

def _check_structure(text):
    """Bound the nesting before the decoder recurses, and refuse any non-ASCII character outside a string."""
    depth, in_string, escaped = 0, False, False
    for char in text:
        if in_string:
            if escaped:
                escaped = False
            elif char == "\\":
                escaped = True
            elif char == '"':
                in_string = False
        elif char == '"':
            in_string = True
        elif char in "[{":
            depth += 1
            if depth > MAX_DEPTH:
                raise Invalid("nesting")
        elif char in "]}":
            depth -= 1
        elif char > "\x7f":
            raise Invalid("token")


def _object(pairs):
    # Keys arrive decoded, so an escaped spelling of a key counts as the same key.
    value = dict(pairs)
    if len(value) != len(pairs):
        raise Invalid("duplicate key")
    return value


def _refuse(token):
    raise Invalid("number")


def parse(raw):
    """Decode one strict JSON document from bytes. Raise Invalid for anything else."""
    if len(raw) > MAX_BYTES:
        raise Invalid("size")
    try:
        text = raw.decode("utf-8")
        _check_structure(text)
        return json.loads(text, object_pairs_hook=_object, parse_float=_refuse, parse_constant=_refuse)
    except Invalid:
        raise
    except ValueError:
        raise Invalid("json") from None


# ---------------------------------------------------------------- schema

def _fields(value, keys):
    if type(value) is not dict or set(value) != set(keys):
        raise Invalid("fields")


def _whole(value, low, high):
    # bool is a subclass of int, so the exact type is compared.
    if type(value) is not int or not low <= value <= high:
        raise Invalid("integer")


def _match(value, pattern):
    if type(value) is not str or not pattern.fullmatch(value):
        raise Invalid("id")


def _array(value, limit):
    if type(value) is not list or len(value) > limit:
        raise Invalid("array")


def _pair(value):
    _match(value["device"], DEVICE)
    if type(value["check"]) is not str or value["check"] not in CHECKS:
        raise Invalid("check")
    return value["device"], value["check"]


def validate(document):
    """Raise Invalid unless the decoded document matches the schema and every event fits a declared item."""
    _fields(document, ("version", "revision", "items", "events"))
    _whole(document["version"], 1, 1)
    _whole(document["revision"], 1, 99)
    _array(document["items"], MAX_ITEMS)
    _array(document["events"], MAX_EVENTS)
    issues = {}
    for item in document["items"]:
        _fields(item, ("device", "check", "issue"))
        pair = _pair(item)
        _match(item["issue"], ISSUE)
        if pair in issues or item["issue"] in issues.values():
            raise Invalid("repeated item")
        issues[pair] = item["issue"]
    if not issues:
        raise Invalid("no items")
    sessions = {}
    for event in document["events"]:
        _event(event, issues, document["revision"])
        if event["event"] == "FACTORY":
            pair = event["device"], event["check"]
            if sessions.setdefault(pair, event["day"]) != event["day"]:
                raise Invalid("second factory session")


def _event(event, issues, revision):
    _fields(event, ("device", "check", "revision", "day", "event", "result", "link"))
    pair = _pair(event)
    if pair not in issues:
        raise Invalid("undeclared item")
    _whole(event["revision"], revision, revision)
    _whole(event["day"], 0, 3650)
    kind = event["event"], event["result"]
    if any(type(word) is not str for word in kind) or kind not in LINKED:
        raise Invalid("event")
    link = issues[pair] if LINKED[kind] else "NONE"
    if event["link"] != link:
        raise Invalid("link")


# ---------------------------------------------------------------- analysis

def group_days(events, device, check):
    """Return {day: set of (event, result)} for one item. A set drops exact duplicates."""
    days = {}
    for event in events:
        if (event["device"], event["check"]) == (device, check):
            days.setdefault(event["day"], set()).add((event["event"], event["result"]))
    return days


def contradictory(seen):
    """True when the records of one day cannot be ordered: PASS with FAIL of one test, or SITE with RETEST."""
    kinds = {event for event, _ in seen}
    return {"SITE", "RETEST"} <= kinds or any({(test, "PASS"), (test, "FAIL")} <= seen for test in TESTS)


def failed(seen):
    """True when a site test or a retest failed on this day."""
    return bool(seen & {("SITE", "FAIL"), ("RETEST", "FAIL")})


def advance(state, seen):
    """Return the state after one day that has no contradiction. The state at the start of the day decides."""
    if failed(seen):
        return "OPEN"
    if ("FIX", "REPORTED") in seen:
        if state == "SITE_REQUIRED" and ("SITE", "PASS") not in seen:
            return state
        # A test on the day of the repair report has no known order, so it cannot confirm that repair.
        return "RETEST_REQUIRED"
    if state == "RETEST_REQUIRED" and ("RETEST", "PASS") in seen:
        return "READY_FOR_REVIEW"
    if state == "SITE_REQUIRED" and ("SITE", "PASS") in seen:
        return "READY_FOR_REVIEW"
    return state


def find_state(days):
    """Return the state of one item after all its days."""
    if any(contradictory(seen) for seen in days.values()):
        return "CONFLICT"
    # Validation allows one factory day, and a contradiction on it was found above.
    factory = [(day, result) for day, seen in days.items() for event, result in seen if event == "FACTORY"]
    if not factory:
        return "FACTORY_REQUIRED"
    start, result = factory[0]
    if result == "FAIL":
        return "FACTORY_FAILED"
    early_failure = any(failed(seen) for day, seen in days.items() if day <= start)
    state = "OPEN" if early_failure else "SITE_REQUIRED"
    for day in sorted(day for day in days if day > start):
        state = advance(state, days[day])
    return state


def analyze(document):
    """Return the report for a validated document. The document is not changed."""
    rows = []
    for item in sorted(document["items"], key=lambda item: (item["device"], item["check"])):
        days = group_days(document["events"], item["device"], item["check"])
        state = find_state(days)
        rows.append({
            "device": item["device"],
            "check": item["check"],
            "issue": item["issue"],
            "state": state,
            "site_failures": sum(("SITE", "FAIL") in seen for seen in days.values()),
            "retest_failures": sum(("RETEST", "FAIL") in seen for seen in days.values()),
            "next": NEXT[state],
        })
    ready = all(row["state"] == "READY_FOR_REVIEW" for row in rows)
    return {"revision": document["revision"], "decision": "READY_FOR_REVIEW" if ready else "HOLD", "items": rows}


def render(value):
    """One line of ASCII JSON with sorted keys and no spaces."""
    return (json.dumps(value, sort_keys=True, separators=(",", ":")) + "\n").encode("ascii")


def evaluate(raw):
    """Return (exit code, output bytes) for the bytes of one document."""
    try:
        document = parse(raw)
        validate(document)
    except Invalid:
        return 2, render({"error": "INVALID"})
    report = analyze(document)
    return int(report["decision"] != "READY_FOR_REVIEW"), render(report)


# ---------------------------------------------------------------- command

def read_document():
    """Read to end of file, or stop at the first byte over the limit without waiting for the rest."""
    data = b""
    while len(data) <= MAX_BYTES:
        try:
            chunk = os.read(0, MAX_BYTES + 1 - len(data))
        except BlockingIOError:
            select.select([0], [], [])
            continue
        if not chunk:
            break
        data += chunk
    return data


def write_all(data):
    """Write every byte to standard output, waiting when a non-blocking stream is full."""
    while data:
        try:
            sent = os.write(1, data)
        except BlockingIOError:
            select.select([], [1], [])
            continue
        if sent <= 0:
            raise OSError("no progress")
        data = data[sent:]


def main(args):
    try:
        try:
            code, output = (2, render({"error": "USAGE"})) if args else evaluate(read_document())
        except OSError:
            code, output = 3, render({"error": "IO_ERROR"})
        try:
            write_all(output)
        except OSError:
            # Standard output itself failed. A second message could only land after a partial first one.
            return 3
        return code
    except KeyboardInterrupt:
        return 130


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
