#!/usr/bin/env python3
"""Verifier for the SQLite nested-EXISTS bug-fix task.

Runs /tests/cases.sql through /workspace/sqlite3 and compares the output,
group by group, with /tests/expected.txt.

Exit 0 = every group matches.  Exit 1 = at least one group differs.
Writes a small JSON report to /logs/verifier/check.json (if writable).
"""
import json
import os
import re
import subprocess
import sys

SQLITE = os.environ.get("SQLITE_BIN", "/workspace/sqlite3")
HERE = os.path.dirname(os.path.abspath(__file__))
CASES = os.path.join(HERE, "cases.sql")
EXPECTED = os.path.join(HERE, "expected.txt")
REPORT = "/logs/verifier/check.json"


def split_groups(text: str):
    """Split output into {group_name: [lines]} using '@@name' markers."""
    out = {}
    cur = None
    for line in text.splitlines():
        m = re.match(r"^@@(\w+)\s*$", line)
        if m:
            cur = m.group(1)
            out[cur] = []
        elif cur is not None:
            out[cur].append(line)
    return out


def main() -> int:
    if not os.path.isfile(SQLITE) or not os.access(SQLITE, os.X_OK):
        print(f"FAIL: {SQLITE} not found or not executable")
        return 1
    with open(CASES, "rb") as f:
        sql = f.read()
    try:
        p = subprocess.run([SQLITE, "-batch", ":memory:"], input=sql,
                           stdout=subprocess.PIPE, stderr=subprocess.PIPE,
                           timeout=120)
    except subprocess.TimeoutExpired:
        print("FAIL: sqlite3 timed out")
        return 1
    if p.returncode != 0:
        print(f"FAIL: sqlite3 exited {p.returncode}")
        print(p.stderr.decode("utf-8", "replace")[:2000])
        return 1
    got = split_groups(p.stdout.decode("utf-8", "replace"))
    exp = split_groups(open(EXPECTED, encoding="utf-8").read())

    bad = []
    for k, want in exp.items():
        g = got.get(k)
        if g != want:
            bad.append(k)
    ok = len(exp) - len(bad)
    print(f"groups: {ok}/{len(exp)} matched")
    for k in bad:
        print(f"  FAIL {k}: expected {exp[k]!r} got {got.get(k)!r}")

    try:
        os.makedirs(os.path.dirname(REPORT), exist_ok=True)
        with open(REPORT, "w", encoding="utf-8") as f:
            json.dump({"groups": len(exp), "matched": ok, "failed": bad}, f, indent=2)
    except OSError:
        pass
    return 0 if not bad else 1


if __name__ == "__main__":
    sys.exit(main())
