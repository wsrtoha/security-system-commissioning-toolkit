"""Shared helpers: the module under test, small document builders and a runner for the real command."""
import importlib.util
import json
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
COMMISSION = ROOT / "commission.py"
CHECKS = ("CALL", "CONTACT", "VIDEO")


def load(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


commission = load("commission_under_test", COMMISSION)
INVALID = b'{"error":"INVALID"}\n'
USAGE = b'{"error":"USAGE"}\n'
IO_ERROR = b'{"error":"IO_ERROR"}\n'


def item(device="D01", check="CONTACT", issue="I01"):
    return {"device": device, "check": check, "issue": issue}


def events(text, device="D01", check="CONTACT", issue="I01", revision=2):
    """Records for one item from text such as "1 FACTORY PASS, 5 SITE FAIL", each with its proper link."""
    records = []
    for part in filter(None, text.split(", ")):
        day, event, result = part.split()
        linked = event in ("FIX", "RETEST") or (event, result) == ("SITE", "FAIL")
        records.append({"device": device, "check": check, "revision": revision, "day": int(day), "event": event,
                        "result": result, "link": issue if linked else "NONE"})
    return records


def packet(**changes):
    """A valid packet with one door contact that passed its factory and site tests."""
    value = {"version": 1, "revision": 2, "items": [item()], "events": events("1 FACTORY PASS, 5 SITE PASS")}
    value.update(changes)
    return value


def encode(value):
    return json.dumps(value).encode("utf-8")


def report(value):
    """The report for a packet that must be valid."""
    commission.validate(value)
    return commission.analyze(value)


def outcome(text):
    """(state, site failures) of one item with these records."""
    row = report(packet(events=events(text)))["items"][0]
    return row["state"], row["site_failures"]


def run_cli(data=b"", args=(), **options):
    proc = subprocess.run([sys.executable, "-B", str(COMMISSION), *args], input=data, capture_output=True, timeout=60,
                          **options)
    return proc.returncode, proc.stdout, proc.stderr
