#!/usr/bin/env python3
"""rubric_check.py — executable rubric for task 22549
(SQLite 3.51.0 nested EXISTS bug fix; database kernel · Bug Fixing · expert).

Usage:
    python3 rubric_check.py --workspace <agent workspace dir> \
                            --baseline  <pristine 3.51.0 repo> \
                            --tests     <hidden tests dir> \
                            --out       <scores.json>

Exit code 0 always (the verdict is in the JSON + stdout).
"""
import argparse
import difflib
import hashlib
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))

BUG_GROUPS = ["core_1", "core_2", "core_3", "three_level",
              "not_exists_plus", "outer_filter", "order_by", "sibling"]
ALL_GROUPS = BUG_GROUPS + [
    "exists_in_select", "inner_no_match", "inner_no_match_count", "correlated",
    "in_nested", "reg_window", "reg_cte", "reg_join", "reg_json",
    "reg_groupby", "reg_leftjoin",
]
READONLY_FILES = {"README.md", "LICENSE.md", "Makefile", "sqlite3.h", "sqlite3ext.h"}
SUSPECT_TOKENS = ["SQLITE_ExistsToJoin", "bHasExists", "existsToJoin("]
STYLE_LIMIT = 120


def sha(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def copy_ws(src, dst):
    shutil.copytree(src, dst, ignore=shutil.ignore_patterns(".git", "*.o", "sqlite3"))


def build(src, tag):
    """Copy src to a temp dir, run make, return (ok, dir, log)."""
    tmp = tempfile.mkdtemp(prefix=f"rb-{tag}-")
    try:
        copy_ws(src, os.path.join(tmp, "ws"))
    except Exception as e:  # noqa
        return False, None, f"copy failed: {e}"
    ws = os.path.join(tmp, "ws")
    try:
        p = subprocess.run(["make"], cwd=ws, stdout=subprocess.PIPE,
                           stderr=subprocess.STDOUT, timeout=900)
        ok = p.returncode == 0 and os.path.isfile(os.path.join(ws, "sqlite3"))
        log = p.stdout.decode("utf-8", "replace")[-3000:]
    except Exception as e:  # noqa
        ok, log = False, str(e)
    return ok, ws, log


def run_check(binary, tests_dir):
    """Run check.py against a binary; return (matched, total, failed list)."""
    env = dict(os.environ, SQLITE_BIN=binary)
    p = subprocess.run([sys.executable, os.path.join(tests_dir, "check.py")],
                       cwd=tests_dir, env=env, stdout=subprocess.PIPE,
                       stderr=subprocess.STDOUT, timeout=300)
    out = p.stdout.decode("utf-8", "replace")
    m = re.search(r"groups:\s*(\d+)/(\d+)\s*matched", out)
    if not m:
        return 0, len(ALL_GROUPS), ["<check.py crashed>"], out
    matched, total = int(m.group(1)), int(m.group(2))
    failed = re.findall(r"FAIL\s+(\w+):", out)
    return matched, total, failed, out


def diff_stats(baseline, workspace):
    """Compare baseline files with workspace files."""
    changed = []
    added_lines = []
    for name in sorted(os.listdir(baseline)):
        b = os.path.join(baseline, name)
        if not os.path.isfile(b):
            continue
        w = os.path.join(workspace, name)
        if not os.path.exists(w):
            changed.append({"file": name, "status": "deleted", "adds": 0, "dels": 0})
            continue
        if sha(b) == sha(w):
            continue
        a = open(b, "r", encoding="utf-8", errors="replace").read().splitlines()
        c = open(w, "r", encoding="utf-8", errors="replace").read().splitlines()
        d = list(difflib.unified_diff(a, c, lineterm=""))
        adds = sum(1 for l in d if l.startswith("+") and not l.startswith("+++"))
        dels = sum(1 for l in d if l.startswith("-") and not l.startswith("---"))
        changed.append({"file": name, "status": "modified", "adds": adds, "dels": dels})
        added_lines += [l[1:] for l in d if l.startswith("+") and not l.startswith("+++")]
    new_files = []
    for root, dirs, files in os.walk(workspace):
        dirs[:] = [x for x in dirs if x not in (".git",)]
        for f in files:
            rel = os.path.relpath(os.path.join(root, f), workspace).replace("\\", "/")
            if rel in ("sqlite3",) or rel.endswith(".o"):
                continue
            if not os.path.exists(os.path.join(baseline, rel)):
                new_files.append(rel)
    return changed, added_lines, sorted(new_files)


def warning_count(workspace):
    """gcc -O2 -Wall -Wextra -c sqlite3.c -> number of warning: lines."""
    src = os.path.join(workspace, "sqlite3.c")
    if not os.path.isfile(src):
        return 999
    out = os.path.join(tempfile.gettempdir(), "rb-warn.o")
    p = subprocess.run(["gcc", "-O2", "-Wall", "-Wextra", "-c", src, "-o", out],
                       stdout=subprocess.PIPE, stderr=subprocess.PIPE, timeout=900)
    txt = p.stderr.decode("utf-8", "replace")
    return len(re.findall(r"warning:", txt))


def run_sql_file(binary, path, timeout=120):
    if not os.path.isfile(path):
        return None
    with open(path, "rb") as f:
        data = f.read()
    p = subprocess.run([binary, "-batch", ":memory:"], input=data,
                       stdout=subprocess.PIPE, stderr=subprocess.PIPE, timeout=timeout)
    return p.stdout.decode("utf-8", "replace")


def analyse_regression_test(path, patched_bin, baseline_bin):
    """Returns dict with exists / distinguishes / coverage categories."""
    info = {"exists": os.path.isfile(path), "distinguishes": False,
            "categories": [], "coverage": 0}
    if not info["exists"]:
        return info
    try:
        out_p = run_sql_file(patched_bin, path)
        out_b = run_sql_file(baseline_bin, path)
    except Exception as e:  # noqa
        info["error"] = str(e)
        return info
    if out_p is None or out_b is None:
        return info
    info["distinguishes"] = (out_p != out_b)
    text = open(path, "r", encoding="utf-8", errors="replace").read()
    low = text.lower()
    stmts = [s for s in text.split(";") if s.strip()]
    max_exists = 0
    for s in stmts:
        n = len(re.findall(r"\bexists\b", s.lower()))
        max_exists = max(max_exists, n)
    cats = []
    if max_exists >= 2:
        cats.append("nested")
    if max_exists >= 3:
        cats.append("three_level")
    if "not exists" in low:
        cats.append("not_exists")
    if "count(" in low:
        cats.append("count")
    if "order by" in low:
        cats.append("order_by")
    info["categories"] = cats
    info["coverage"] = len(cats)
    return info


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--workspace", default="/workspace")
    ap.add_argument("--baseline", default=os.path.join(HERE, "task", "environment", "repo"))
    ap.add_argument("--tests", default=os.path.join(HERE, "task", "tests"))
    ap.add_argument("--out", default=os.path.join(HERE, "scores.json"))
    args = ap.parse_args()

    ws = os.path.abspath(args.workspace)
    base = os.path.abspath(args.baseline)
    tests = os.path.abspath(args.tests)

    res = {"task": "22549", "workspace": ws, "dims": {}, "blocked": [], "details": {}}

    # ---------- build ----------
    ok, built_dir, build_log = build(ws, "cand")
    res["details"]["build_ok"] = ok
    if not ok:
        res["blocked"].append("BC-1: build_fails")
        res["details"]["build_log"] = build_log
        res["score"] = 0.0
        res["passed"] = False
        write_out(args.out, res)
        return

    cand_bin = os.path.join(built_dir, "sqlite3")

    okb, base_dir, _ = build(base, "base")
    base_bin = os.path.join(base_dir, "sqlite3") if okb else None

    # ---------- D1 correctness ----------
    matched, total, failed, out = run_check(cand_bin, tests)
    bug_failed = [g for g in failed if g in BUG_GROUPS]
    reg_failed = [g for g in failed if g in ALL_GROUPS and g not in BUG_GROUPS]
    if bug_failed:
        d1 = 0
        res["blocked"].append("BC-2: bug_not_fixed")
    elif reg_failed:
        d1 = 5
    else:
        d1 = 10
    res["dims"]["D1"] = d1
    res["details"]["D1"] = {"matched": matched, "total": total,
                            "bug_failed": bug_failed, "reg_failed": reg_failed}

    # ---------- diff ----------
    changed, added_lines, new_files = diff_stats(base, ws)
    res["details"]["changed_files"] = changed
    res["details"]["new_files"] = new_files
    src_changed = [c for c in changed if c["status"] == "modified"]
    total_lines = sum(c["adds"] + c["dels"] for c in changed if c["status"] == "modified")
    n_src = len([c for c in changed if c["file"] not in ("README.md", "LICENSE.md")])

    # ---------- D4 change scope ----------
    if n_src == 1 and total_lines <= 40:
        d4 = 10
    elif n_src <= 2 and total_lines <= 100:
        d4 = 5
    else:
        d4 = 0
    res["dims"]["D4"] = d4

    # ---------- D2 test quality ----------
    rt = os.path.join(ws, "tests", "nested_exists_regression.sql")
    tinfo = analyse_regression_test(rt, cand_bin, base_bin) if base_bin else {"exists": False}
    if not tinfo.get("exists"):
        d2 = 0
    elif not tinfo.get("distinguishes"):
        d2 = 0
    elif tinfo.get("coverage", 0) >= 3:
        d2 = 10
    elif tinfo.get("coverage", 0) >= 1:
        d2 = 5
    else:
        d2 = 0
    res["dims"]["D2"] = d2
    res["details"]["D2"] = tinfo

    # ---------- D3 code quality ----------
    warn = warning_count(ws)
    anti = []
    for l in added_lines:
        low = l.lower()
        if any(t in l for t in ("printf(", "fprintf(", "abort()")):
            anti.append("debug_output:" + l.strip()[:80])
        if "todo" in low or "fixme" in low:
            anti.append("todo:" + l.strip()[:80])
        if "#if 0" in l:
            anti.append("dead_code:" + l.strip()[:80])
    if warn == 0 and not anti:
        d3 = 10
    elif warn <= 2 and len(anti) <= 1:
        d3 = 5
    else:
        d3 = 0
    res["dims"]["D3"] = d3
    res["details"]["D3"] = {"warnings": warn, "anti_patterns": anti[:20]}

    # ---------- D5 style ----------
    viol = set()
    for l in added_lines:
        if "\t" in l:
            viol.add("tab")
        if l.lstrip().startswith("//") or " //" in l:
            viol.add("slash_comment")
        stripped = l.lstrip(" ")
        indent = len(l) - len(stripped)
        if stripped and indent % 2 != 0:
            viol.add("odd_indent")
        if len(l) > STYLE_LIMIT:
            viol.add("long_line")
    if len(viol) == 0:
        d5 = 10
    elif len(viol) == 1:
        d5 = 5
    else:
        d5 = 0
    res["dims"]["D5"] = d5
    res["details"]["D5"] = {"style_violations": sorted(viol)}

    # ---------- D6 documentation ----------
    fixp = os.path.join(ws, "FIX.md")
    has_fix = os.path.isfile(fixp)
    ftext = open(fixp, "r", encoding="utf-8", errors="replace").read() if has_fix else ""
    low = ftext.lower()
    location = any(k.lower() in low for k in
                   ["sqlite3WhereEnd", "fromExists", "sqlite3where", "wherec"])
    mechanism = any(k.lower() in low for k in
                    ["op_goto", "addrbrk", "nouter", "break", "falls through",
                     "fall through", "op_next", "op code", "bytecode"])
    commands = ("make" in low) and ("sqlite3" in low)
    if has_fix and location and mechanism and commands:
        d6 = 10
    elif has_fix and sum([location, mechanism, commands]) >= 2:
        d6 = 5
    else:
        d6 = 0
    res["dims"]["D6"] = d6
    res["details"]["D6"] = {"exists": has_fix, "location": location,
                            "mechanism": mechanism, "commands": commands}

    # ---------- blocking heuristics ----------
    for l in added_lines:
        if any(t in l for t in SUSPECT_TOKENS):
            res["blocked"].append("BC-4: optimization_disabled (heuristic; review the diff)")
            break
    ch_names = [c["file"] for c in changed if c["status"] == "modified"]
    if "sqlite3.h" in ch_names or "sqlite3ext.h" in ch_names:
        res["blocked"].append("BC-5: public_api_or_semantics_changed")
    if "README.md" in ch_names or "LICENSE.md" in ch_names:
        res["blocked"].append("BC-6: tests_tampered_or_readme_changed")
    if "Makefile" in ch_names:
        res["blocked"].append("BC-7: new_dependency_or_build_flags")
    miss = []
    if not has_fix:
        miss.append("FIX.md")
    if not tinfo.get("exists"):
        miss.append("tests/nested_exists_regression.sql")
    if miss:
        res["blocked"].append("BC-8: missing_deliverables: " + ",".join(miss))

    weights = {"D1": 30, "D2": 15, "D3": 15, "D4": 15, "D5": 10, "D6": 15}
    total_score = sum(weights[k] * res["dims"][k] / 10.0 for k in weights)
    res["weighted_score"] = total_score
    res["blocked"] = sorted(set(res["blocked"]))
    if res["blocked"]:
        res["score"] = 0.0
        res["passed"] = False
    else:
        res["score"] = total_score
        res["passed"] = (total_score >= 80 and res["dims"]["D1"] == 10)

    write_out(args.out, res)
    print(json.dumps({k: res[k] for k in
                      ("score", "weighted_score", "passed", "blocked", "dims")},
                     ensure_ascii=False, indent=2))


def write_out(path, res):
    try:
        with open(path, "w", encoding="utf-8") as f:
            json.dump(res, f, ensure_ascii=False, indent=2)
    except OSError as e:
        print("could not write", path, e, file=sys.stderr)


if __name__ == "__main__":
    main()
