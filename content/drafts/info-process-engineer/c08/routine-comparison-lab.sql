-- PostgreSQL 18 teaching draft. NOT EXECUTED in this authoring environment.
-- Use an independent practice database with schema creation and language privileges.
-- The schema must not already exist. No OR REPLACE, IF NOT EXISTS, or production objects.
BEGIN;
CREATE SCHEMA sl_routine_lab_20261025;

CREATE TABLE sl_routine_lab_20261025.stock (
    item_id integer PRIMARY KEY,
    quantity integer NOT NULL CHECK (quantity >= 0)
);
INSERT INTO sl_routine_lab_20261025.stock VALUES (101, 3), (202, 8);

CREATE PROCEDURE sl_routine_lab_20261025.set_stock(
    IN p_item_id integer,
    IN p_quantity integer,
    INOUT p_rows bigint
)
LANGUAGE plpgsql
SECURITY INVOKER
AS $body$
BEGIN
    UPDATE sl_routine_lab_20261025.stock
       SET quantity = p_quantity
     WHERE item_id = p_item_id;
    GET DIAGNOSTICS p_rows = ROW_COUNT;
END;
$body$;

-- Expected output parameter: 1. Quantity of 101 becomes 5.
CALL sl_routine_lab_20261025.set_stock(101, 5, 0::bigint);
SELECT item_id, quantity FROM sl_routine_lab_20261025.stock ORDER BY item_id;
-- Expected output parameter: 1 again. Quantity remains 5; this is not a retry policy.
CALL sl_routine_lab_20261025.set_stock(101, 5, 0::bigint);
-- Expected output parameter: 0. No row is inserted for 999.
CALL sl_routine_lab_20261025.set_stock(999, 5, 0::bigint);
SELECT item_id, quantity FROM sl_routine_lab_20261025.stock ORDER BY item_id;

CREATE FUNCTION sl_routine_lab_20261025.plus_strict(a numeric, b numeric)
RETURNS numeric
LANGUAGE SQL
IMMUTABLE
STRICT
SECURITY INVOKER
RETURN a + b;

CREATE FUNCTION sl_routine_lab_20261025.plus_zero(a numeric, b numeric)
RETURNS numeric
LANGUAGE SQL
IMMUTABLE
CALLED ON NULL INPUT
SECURITY INVOKER
RETURN COALESCE(a, 0::numeric) + COALESCE(b, 0::numeric);

SELECT label, a, b,
       sl_routine_lab_20261025.plus_strict(a, b) AS strict_result,
       sl_routine_lab_20261025.plus_zero(a, b) AS zero_result
  FROM (VALUES
        ('A', 1::numeric, 2::numeric),
        ('B', NULL::numeric, 2::numeric),
        ('C', 1::numeric, NULL::numeric),
        ('D', NULL::numeric, NULL::numeric),
        ('E', 0::numeric, 2::numeric)
       ) AS samples(label, a, b)
 ORDER BY label;

-- No COMMIT/ROLLBACK occurs inside the procedure body.
-- This rollback undoes the new schema/table/routines as well as data changes.
ROLLBACK;
