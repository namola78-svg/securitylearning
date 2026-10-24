-- PostgreSQL 18 / 새 실습용 DB에서 실행하는 독립 예제
-- 아래 결과표는 예상값이며 이번 환경에서 실행한 로그가 아니다.
BEGIN;

CREATE SCHEMA sl_lesson_c08_20261024;

CREATE TABLE sl_lesson_c08_20261024.stock (
    item_id integer PRIMARY KEY,
    quantity integer NOT NULL CHECK (quantity >= 0)
);

INSERT INTO sl_lesson_c08_20261024.stock (item_id, quantity)
VALUES (101, 3), (202, 5);

CREATE PROCEDURE sl_lesson_c08_20261024.add_stock(
    p_item_id integer,
    p_delta integer
)
LANGUAGE SQL
BEGIN ATOMIC
    UPDATE sl_lesson_c08_20261024.stock
       SET quantity = quantity + p_delta
     WHERE item_id = p_item_id;
END;

CALL sl_lesson_c08_20261024.add_stock(101, 2);

-- 관찰 A: (101, 5), (202, 5)를 예상한다.
SELECT item_id, quantity
  FROM sl_lesson_c08_20261024.stock
 ORDER BY item_id;

CALL sl_lesson_c08_20261024.add_stock(101, 2);
CALL sl_lesson_c08_20261024.add_stock(999, 2);

-- 관찰 B: (101, 7), (202, 5)를 예상한다.
-- 999 행은 자동 생성되지 않는다.
SELECT item_id, quantity
  FROM sl_lesson_c08_20261024.stock
 ORDER BY item_id;

ROLLBACK;
