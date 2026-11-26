-- PostgreSQL 18 / 새 실습용 DB에서 실행하는 독립 예제
-- 아래 결과표는 예상값이며 이번 환경에서 실행한 로그가 아니다.
BEGIN;

CREATE SCHEMA sl_lesson_c16_20261024;

CREATE FUNCTION sl_lesson_c16_20261024.minutes_to_seconds(
    p_minutes numeric
)
RETURNS numeric
LANGUAGE SQL
IMMUTABLE
STRICT
RETURN p_minutes * 60;

-- 한 번의 호출에서 numeric 값 하나를 예상한다.
SELECT sl_lesson_c16_20261024.minutes_to_seconds(2.5) AS seconds;

-- 입력 행 네 개마다 함수를 적용한다.
SELECT label,
       sl_lesson_c16_20261024.minutes_to_seconds(minutes) AS seconds
  FROM (VALUES
        ('A', 1::numeric),
        ('B', 2.5::numeric),
        ('C', 0::numeric),
        ('D', NULL::numeric)
       ) AS samples(label, minutes)
 ORDER BY label;

ROLLBACK;
