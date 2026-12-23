# FIX — SQLite 3.51.0: nested EXISTS returns no rows

## Root cause

SQLite 3.51.0 added the EXISTS-to-JOIN optimization (`existsToJoin()` in
`sqlite3WhereEnd()`'s caller code, guarded by `SQLITE_ExistsToJoin`).  It
turns a `WHERE EXISTS (SELECT ...)` term into a regular nested-loop join with
the subquery's tables inlined; the inlined table is flagged with
`SrcItem.fg.fromExists`.

In `sqlite3WhereEnd()` the code that generates the "end of loop" part of a
join loop does, for every level whose source has `fromExists` set:

```c
      if( pTabList->a[pLevel->iFrom].fg.fromExists ){
        sqlite3VdbeAddOp2(v, OP_Goto, 0, sqlite3VdbeCurrentAddr(v)+2);
      }
```

This emits an `OP_Goto` that skips the level's `OP_Next` — i.e. "a row was
found, leave this loop" (EXISTS only needs one row).  That is correct when
there is exactly one EXISTS loop.

When two EXISTS subqueries are nested, the EXISTS-to-JOIN rewrite leaves two
`fromExists` loops, one inside the other.  The loop-end code is emitted from
the innermost level outward, and the outer level's `OP_Goto` is placed right
after the inner loop's `OP_Next`.  So when the inner loop simply runs out of
rows (no match), it *falls through* into the outer level's "break" `OP_Goto`
— which skips the outer `OP_Next` and terminates the whole query.  The next
row of the outer table is never tried, so the query returns no rows at all.

## Fix (reference.patch)

`sqlite3.c`, `sqlite3WhereEnd()`, one hunk (the upstream 3.51.1 fix):

- only the innermost level (`i == pWInfo->nLevel-1`) emits the break;
- count the consecutive enclosing `fromExists` levels (`nOuter`) and emit
  `OP_Goto 0, pLevel[-nOuter].addrBrk` so a successful row leaves *all*
  nested EXISTS loops at once;
- add `VdbeComment((v, "EXISTS break"))`.

Levels that are not the innermost get no break instruction, so their inner
loop's normal exhaustion falls through to the enclosing `OP_Next` as usual.

## Verification

    cd /workspace
    make                                   # gcc -O2, no errors
    ./sqlite3 :memory: < tests/nested_exists_regression.sql

On the unpatched source the queries `basic`, `row`, `count`, `3level`,
`notexists`, `sibling` print nothing (and `count` prints 0); after the patch
each prints its expected row:

    basic|1234
    row|big string value
    count|1
    3level|1234
    notexists|1234
    sibling|1234
    neg_count|0

(and `neg_empty` stays empty in both versions).

`EXPLAIN` before the patch shows `Goto 0, <next>` placed after `Next` of the
inner loop; after the patch the inner `OP_Next` falls through directly to the
outer `OP_Next`.
