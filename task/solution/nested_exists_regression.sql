-- Regression test: nested EXISTS subqueries (SQLite 3.51.0)
-- Run:     ./sqlite3 :memory: < tests/nested_exists_regression.sql
-- Before the fix only the @@neg_* queries look right; after the fix every
-- query prints its expected row.
PRAGMA automatic_index = off;

CREATE TABLE t1(xx);
INSERT INTO t1 VALUES('big string value');
CREATE TABLE t2(ii);
INSERT INTO t2 VALUES(100);
INSERT INTO t2 VALUES(200);
CREATE TABLE t3(yy);
INSERT INTO t3 VALUES(200);
CREATE TABLE t4(zz);
INSERT INTO t4 VALUES(200);

-- basic nested EXISTS
SELECT 'basic', 1234 WHERE EXISTS (
  SELECT 1 FROM t2 WHERE EXISTS ( SELECT 1 FROM t3 WHERE yy==t2.ii )
);

-- same, row comes from another table
SELECT 'row', xx FROM t1 WHERE EXISTS (
  SELECT 1 FROM t2 WHERE EXISTS ( SELECT 1 FROM t3 WHERE yy==t2.ii )
);

-- count(*)
SELECT 'count', count(*) FROM t1 WHERE EXISTS (
  SELECT 1 FROM t2 WHERE EXISTS ( SELECT 1 FROM t3 WHERE yy==t2.ii )
);

-- three levels
SELECT '3level', 1234 WHERE EXISTS (
  SELECT 1 FROM t2 WHERE EXISTS (
    SELECT 1 FROM t3 WHERE EXISTS ( SELECT 1 FROM t4 WHERE zz==t3.yy ) AND yy==t2.ii
  )
);

-- NOT EXISTS next to it
SELECT 'notexists', 1234 WHERE EXISTS (
  SELECT 1 FROM t2 WHERE EXISTS ( SELECT 1 FROM t3 WHERE yy==t2.ii )
) AND NOT EXISTS ( SELECT 1 FROM t3 WHERE yy=999 );

-- sibling EXISTS
SELECT 'sibling', 1234 WHERE EXISTS ( SELECT 1 FROM t3 WHERE yy==200 )
  AND EXISTS ( SELECT 1 FROM t2 WHERE EXISTS ( SELECT 1 FROM t3 WHERE yy==t2.ii ) );

-- negative cases: must stay empty/0
SELECT 'neg_empty', 1234 WHERE EXISTS (
  SELECT 1 FROM t2 WHERE EXISTS ( SELECT 1 FROM t3 WHERE yy==999 )
);
SELECT 'neg_count', count(*) FROM t1 WHERE EXISTS (
  SELECT 1 FROM t2 WHERE EXISTS ( SELECT 1 FROM t3 WHERE yy==999 )
);
