-- Run: ./sqlite3 :memory: < tests/nested_exists_regression.sql
-- Each "Expect:" comment gives the next statement's output in shell list mode.
-- Missing positive-case rows expose the unpatched nested EXISTS regression.
CREATE TABLE t1(xx);
INSERT INTO t1 VALUES('big string value');
PRAGMA automatic_index = off;
CREATE TABLE t2(ii);
INSERT INTO t2 VALUES(100);
INSERT INTO t2 VALUES(200);
CREATE TABLE t3(yy);
INSERT INTO t3 VALUES(200);

-- Expect: 1234
SELECT 1234 WHERE EXISTS (
  SELECT 1 FROM t2 WHERE EXISTS (SELECT 1 FROM t3 WHERE yy==t2.ii)
);

-- Expect: projection|big string value
SELECT 'projection', xx FROM t1 WHERE EXISTS (
  SELECT 1 FROM t2 WHERE EXISTS (SELECT 1 FROM t3 WHERE yy==t2.ii)
);

-- Expect: count|1
SELECT 'count', count(*) FROM t1 WHERE EXISTS (
  SELECT 1 FROM t2 WHERE EXISTS (SELECT 1 FROM t3 WHERE yy==t2.ii)
);

-- Expect: and_condition|big string value
SELECT 'and_condition', xx FROM t1 WHERE xx='big string value' AND EXISTS (
  SELECT 1 FROM t2 WHERE EXISTS (SELECT 1 FROM t3 WHERE yy==t2.ii)
);

-- Expect: order_by|big string value
SELECT 'order_by', xx FROM t1 WHERE EXISTS (
  SELECT 1 FROM t2 WHERE EXISTS (SELECT 1 FROM t3 WHERE yy==t2.ii)
) ORDER BY xx;

-- Expect: sibling|big string value
SELECT 'sibling', xx FROM t1
WHERE EXISTS (SELECT 1 FROM t3 WHERE yy=200)
  AND EXISTS (
    SELECT 1 FROM t2 WHERE EXISTS (SELECT 1 FROM t3 WHERE yy==t2.ii)
  );

-- Expect: no_match|0
SELECT 'no_match', count(*) FROM t1 WHERE EXISTS (
  SELECT 1 FROM t2 WHERE EXISTS (SELECT 1 FROM t3 WHERE yy==t2.ii+1)
);

CREATE TABLE t4(zz);
INSERT INTO t4 VALUES(200);
-- Expect: three_levels|1234
SELECT 'three_levels', 1234 WHERE EXISTS (
  SELECT 1 FROM t2 WHERE EXISTS (
    SELECT 1 FROM t3 WHERE yy==t2.ii
      AND EXISTS (SELECT 1 FROM t4 WHERE zz==t3.yy)
  )
);

-- The nested positive EXISTS inside NOT EXISTS must find ii=200.
-- Expect: not_exists_match|0
SELECT 'not_exists_match', count(*) FROM t1 WHERE NOT EXISTS (
  SELECT 1 FROM t4 WHERE EXISTS (
    SELECT 1 FROM t2 WHERE EXISTS (
      SELECT 1 FROM t3 WHERE yy==t2.ii AND yy==t4.zz
    )
  )
);

-- Expect: not_exists_no_match|big string value
SELECT 'not_exists_no_match', xx FROM t1 WHERE NOT EXISTS (
  SELECT 1 FROM t2 WHERE EXISTS (SELECT 1 FROM t3 WHERE yy==t2.ii+1)
);

-- Expect: inner_not_exists|big string value
SELECT 'inner_not_exists', xx FROM t1 WHERE EXISTS (
  SELECT 1 FROM t2 WHERE ii=100
    AND NOT EXISTS (SELECT 1 FROM t3 WHERE yy==t2.ii)
);

-- Controls: a single EXISTS and an equivalent join.
-- Expect: single_exists|big string value
SELECT 'single_exists', xx FROM t1
WHERE EXISTS (SELECT 1 FROM t3 WHERE yy=200);
-- Expect: join_control|big string value
SELECT 'join_control', xx FROM t1, t2 JOIN t3 ON yy==t2.ii;

-- Multiple successful rows must not multiply the outer result.
INSERT INTO t2 VALUES(200), (300);
INSERT INTO t3 VALUES(200), (300);
INSERT INTO t1 VALUES('other value');
-- Expect: duplicate_matches|2
SELECT 'duplicate_matches', count(*) FROM t1 WHERE EXISTS (
  SELECT 1 FROM t2 WHERE EXISTS (SELECT 1 FROM t3 WHERE yy==t2.ii)
);

-- The inner predicate also depends on the original outer query.
-- Expect: correlated|big string value
SELECT 'correlated', xx FROM t1 WHERE EXISTS (
  SELECT 1 FROM t2 WHERE EXISTS (
    SELECT 1 FROM t3 WHERE yy==t2.ii AND t1.xx='big string value'
  )
) ORDER BY xx;

-- Exercise indexed scans with automatic indexes still disabled.
CREATE INDEX t2_ii ON t2(ii);
CREATE INDEX t3_yy ON t3(yy);
-- Expect: indexed|2
SELECT 'indexed', count(*) FROM t1 WHERE EXISTS (
  SELECT 1 FROM t2 WHERE EXISTS (SELECT 1 FROM t3 WHERE yy==t2.ii)
);

-- OFFSET skips a successful outer row, including all its EXISTS matches.
CREATE INDEX t1_xx ON t1(xx);
-- Expect: offset|other value
SELECT 'offset', xx FROM t1 WHERE EXISTS (
  SELECT 1 FROM t2 WHERE EXISTS (SELECT 1 FROM t3 WHERE yy==t2.ii)
) ORDER BY xx LIMIT 2 OFFSET 1;

DELETE FROM t3;
-- Expect: empty_inner|0
SELECT 'empty_inner', count(*) FROM t1 WHERE EXISTS (
  SELECT 1 FROM t2 WHERE EXISTS (SELECT 1 FROM t3 WHERE yy==t2.ii)
);
