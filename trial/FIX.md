# Nested EXISTS regression

The fix changes only internal WHERE-loop code generation in `sqlite3.c`.
EXISTS-to-JOIN remains enabled; no public API, build files, or dependencies
change.

## Root cause

`existsToJoin()` recursively converts eligible WHERE-clause EXISTS expressions
into additional FROM terms. It marks these terms `SrcItem.fg.fromExists` and
uses `JT_CROSS` to keep them after the preceding terms. The reported query
therefore scans `t2` and then `t3` as two EXISTS loops.

Previously, `sqlite3WhereEnd()` emitted a `Goto` immediately before each
EXISTS loop's advancement instruction (`Next` in this example). This skips
advancement after a successful match, preventing duplicate results. However,
the outer loop's `Goto` was also reached when the inner loop exhausted its
rows without finding a match.

For `t2.ii=100`, the only `t3.yy=200` fails the comparison. The inner `Next`
finishes, then execution reaches the outer success-only `Goto`, skips the
outer `Next`, and exits without ever examining `t2.ii=200`. With a single
EXISTS loop, predicate failure jumps directly to that loop's advancement,
so this particular mistake is not exposed.

## Change

`sqlite3WhereEnd()` now emits one success-only jump before loop termination
code. It targets the break label of the first (outermost) EXISTS loop,
exiting all appended EXISTS loops after a successful match. The old
per-loop jumps are removed. Exhausting an unsuccessful inner scan can now
fall through to advancement of its parent scan.

`sqlite3WhereBegin()` also retains that outermost EXISTS break label as
`WhereInfo.iContinue`. Callers use this label when a completed row is
discarded by OFFSET or DISTINCT. Such a row has already satisfied EXISTS;
continuing inside an EXISTS scan could revisit the same outer row through
another matching combination. Ordinary queries retain their existing
continuation labels, and predicate-failure labels remain unchanged.

## Verification

Commands were run from the supplied workspace directory. Before editing the
source, the original binary was preserved:

```sh
make
cp sqlite3 /tmp/sqlite3-nested-exists-unpatched
```

Build and run the regression script with the fix:

```sh
make CC=gcc
./sqlite3 :memory: < tests/nested_exists_regression.sql
```

The script is plain SQL. Its `-- Expect:` comments specify all 18 output
lines. The first line is `1234`. It covers the reported projection, count,
AND, ORDER BY and sibling EXISTS shapes, plus no match, three levels,
NOT EXISTS, duplicate matches, outer correlation, indexes, OFFSET, an empty
inner table, and single-EXISTS/join controls.

The original binary produces only 10 output lines, omits `1234`, and also
gets several counts wrong:

```sh
/tmp/sqlite3-nested-exists-unpatched :memory: < tests/nested_exists_regression.sql
```

An assertion-enabled build passed the same script:

```sh
gcc -O0 -g -DSQLITE_DEBUG -o /tmp/sqlite3-nested-exists-debug \
  shell.c sqlite3.c -ldl -lpthread -lm
/tmp/sqlite3-nested-exists-debug :memory: < tests/nested_exists_regression.sql
```

Exact output was checked against the comments with Python's standard library
(Python is only a verification tool, not a build or runtime dependency):

```sh
python3 - <<'PY'
from pathlib import Path
import subprocess

sql = Path('tests/nested_exists_regression.sql').read_text()
expected = [line[len('-- Expect: '):] for line in sql.splitlines()
            if line.startswith('-- Expect: ')]
for binary in ['./sqlite3', '/tmp/sqlite3-nested-exists-debug',
               '/tmp/sqlite3-nested-exists-unpatched']:
    result = subprocess.run([binary, ':memory:'], input=sql, text=True,
                            capture_output=True, check=True)
    actual = result.stdout.splitlines()
    if binary.endswith('-unpatched'):
        assert actual != expected
    else:
        assert actual == expected, (binary, actual, expected)
    print(binary, len(actual), 'output lines')
PY
```

Additional differential verification used the temporary harness
`python3 /tmp/nested_exists_differential.py`: 6,480 query comparisons passed
against the system Python SQLite 3.37.2. This covered 18 query shapes over
30 deterministic random datasets, including NULLs, duplicates and empty
tables, with no indexes, ascending indexes or descending indexes, automatic
indexes on/off, and both optimized and assertion-enabled patched builds.
The query shapes also included joins, DISTINCT, GROUP BY and LIMIT/OFFSET.

`EXPLAIN QUERY PLAN` for the reported SELECT still shows `SCAN t2 EXISTS`
and `SCAN t3 EXISTS`. `EXPLAIN` shows the success jump bypassing both scans,
while failed inner scans fall through to the outer `Next`.

Finally, `git diff --check` passed.
