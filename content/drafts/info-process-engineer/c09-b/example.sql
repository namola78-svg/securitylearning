-- PostgreSQL 18 / 독립 실습 DB용 초안
-- 이번 환경에서는 실행하지 않았다. 계획·시간은 실행 후 직접 기록한다.
BEGIN;

CREATE TEMP TABLE sl_query_demo_20261024 (
    item_id integer,
    group_id integer
);
INSERT INTO sl_query_demo_20261024 VALUES
    (1, 2), (2, 1), (3, 2), (4, 2), (5, 3);

EXPLAIN
SELECT item_id
  FROM sl_query_demo_20261024
 WHERE group_id = 2
 ORDER BY item_id;

EXPLAIN (ANALYZE, BUFFERS)
SELECT item_id
  FROM sl_query_demo_20261024
 WHERE group_id = 2
 ORDER BY item_id;

ROLLBACK;
