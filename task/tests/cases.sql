CREATE TABLE t1(xx);
INSERT INTO t1 VALUES('big string value');
PRAGMA automatic_index = off;
CREATE TABLE t2(ii);
INSERT INTO t2 VALUES(100);
INSERT INTO t2 VALUES(200);
CREATE TABLE t3(yy);
INSERT INTO t3 VALUES(200);
CREATE TABLE t4(zz);
INSERT INTO t4 VALUES(200);

.print @@core_1
SELECT 1234 WHERE EXISTS ( SELECT 1 FROM t2 WHERE EXISTS ( SELECT 1 FROM t3 WHERE yy==t2.ii ) );
.print @@core_2
SELECT xx FROM t1 WHERE EXISTS ( SELECT 1 FROM t2 WHERE EXISTS ( SELECT 1 FROM t3 WHERE yy==t2.ii ) );
.print @@core_3
SELECT count(*) FROM t1 WHERE EXISTS ( SELECT 1 FROM t2 WHERE EXISTS ( SELECT 1 FROM t3 WHERE yy==t2.ii ) );
.print @@three_level
SELECT 1234 WHERE EXISTS ( SELECT 1 FROM t2 WHERE EXISTS ( SELECT 1 FROM t3 WHERE EXISTS ( SELECT 1 FROM t4 WHERE zz==t3.yy ) AND yy==t2.ii ) );
.print @@not_exists_plus
SELECT 1234 WHERE EXISTS ( SELECT 1 FROM t2 WHERE EXISTS ( SELECT 1 FROM t3 WHERE yy==t2.ii ) ) AND NOT EXISTS ( SELECT 1 FROM t3 WHERE yy=999 );
.print @@outer_filter
SELECT xx FROM t1 WHERE xx LIKE 'big%' AND EXISTS ( SELECT 1 FROM t2 WHERE EXISTS ( SELECT 1 FROM t3 WHERE yy==t2.ii ) );
.print @@order_by
SELECT 1234 WHERE EXISTS ( SELECT 1 FROM t2 WHERE EXISTS ( SELECT 1 FROM t3 WHERE yy==t2.ii ) ) ORDER BY 1;
.print @@sibling
SELECT 1234 WHERE EXISTS ( SELECT 1 FROM t3 WHERE yy==200 ) AND EXISTS ( SELECT 1 FROM t2 WHERE EXISTS ( SELECT 1 FROM t3 WHERE yy==t2.ii ) );
.print @@exists_in_select
SELECT EXISTS ( SELECT 1 FROM t2 WHERE EXISTS ( SELECT 1 FROM t3 WHERE yy==t2.ii ) );
.print @@inner_no_match
SELECT 1234 WHERE EXISTS ( SELECT 1 FROM t2 WHERE EXISTS ( SELECT 1 FROM t3 WHERE yy==999 ) );
.print @@inner_no_match_count
SELECT count(*) FROM t1 WHERE EXISTS ( SELECT 1 FROM t2 WHERE EXISTS ( SELECT 1 FROM t3 WHERE yy==999 ) );
.print @@correlated
SELECT ii, EXISTS ( SELECT 1 FROM t3 WHERE EXISTS ( SELECT 1 FROM t4 WHERE zz==t2.ii ) ) FROM t2 ORDER BY 1;
.print @@in_nested
SELECT 1234 WHERE 200 IN (SELECT ii FROM t2 WHERE EXISTS ( SELECT 1 FROM t3 WHERE yy==t2.ii ));

.print @@reg_window
CREATE TABLE r(x INTEGER);
INSERT INTO r VALUES(3),(1),(2);
SELECT x, row_number() OVER (ORDER BY x) FROM r;
.print @@reg_cte
WITH c AS (SELECT x*2 AS y FROM r) SELECT sum(y) FROM c;
.print @@reg_join
SELECT r.x, t2.ii FROM r JOIN t2 ON t2.ii = r.x*100 ORDER BY r.x;
.print @@reg_json
SELECT json_extract('{"a":1,"b":[2,3]}','$.a'), json_array_length('{"a":1,"b":[2,3]}','$.b');
.print @@reg_groupby
SELECT ii%100 AS m, count(*) FROM t2 GROUP BY 1 ORDER BY 1;
.print @@reg_leftjoin
SELECT r.x, t2.ii FROM r LEFT JOIN t2 ON t2.ii = r.x*100 ORDER BY r.x;
