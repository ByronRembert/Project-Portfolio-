-- ============================================================
-- Week 9 Assignment - Temporal Data, Audit Trails, and Change Tracking
-- Completed SQL Exercises
-- MySQL 8+
--
-- Run the supplied week9_temporal_audit_lab.sql first.
-- ============================================================

USE temporal_lab;

-- ============================================================
-- Exercise 2 - TIMESTAMP and Time Zones
-- ============================================================
SELECT @@session.time_zone;

-- ============================================================
-- Exercise 3 - Current Salary from History
-- ============================================================
SELECT
    e.full_name AS employee,
    h.salary,
    h.valid_from,
    h.recorded_at,
    h.recorded_by
FROM employees e
JOIN employee_salary_history h
    ON e.employee_id = h.employee_id
WHERE h.valid_to IS NULL
ORDER BY e.employee_id;

-- ============================================================
-- Exercise 4 - As-of Salary: 2024-08-15
-- Half-open interval: valid_from <= date AND valid_to > date
-- ============================================================
SELECT
    e.full_name AS employee,
    h.salary,
    h.valid_from,
    h.valid_to
FROM employees e
JOIN employee_salary_history h
    ON e.employee_id = h.employee_id
WHERE h.valid_from <= '2024-08-15'
  AND (h.valid_to > '2024-08-15' OR h.valid_to IS NULL)
ORDER BY e.employee_id;

-- ============================================================
-- Exercise 5 - Salary Timeline for Employee 1
-- Completed periods show the number of days they lasted.
-- Current/open period returns NULL for days_in_period.
-- ============================================================
SELECT
    salary_history_id,
    employee_id,
    salary,
    valid_from,
    valid_to,
    CASE
        WHEN valid_to IS NOT NULL THEN DATEDIFF(valid_to, valid_from)
        ELSE NULL
    END AS days_in_period,
    recorded_at,
    recorded_by
FROM employee_salary_history
WHERE employee_id = 1
ORDER BY valid_from;

-- ============================================================
-- Exercise 7 - Historical Address for Customer 101 on 2025-03-01
-- ============================================================
SELECT
    c.customer_name,
    a.street,
    a.city,
    a.state,
    a.postal_code,
    a.valid_from,
    a.valid_to
FROM customers c
JOIN customer_address_history a
    ON c.customer_id = a.customer_id
WHERE c.customer_id = 101
  AND a.valid_from <= '2025-03-01'
  AND (a.valid_to > '2025-03-01' OR a.valid_to IS NULL);

-- ============================================================
-- Exercise 8 - Current Address for Every Customer
-- ============================================================
SELECT
    c.customer_id,
    c.customer_name,
    a.street,
    a.city,
    a.state,
    a.postal_code
FROM customers c
JOIN customer_address_history a
    ON c.customer_id = a.customer_id
WHERE a.valid_to IS NULL
ORDER BY c.customer_id;

-- ============================================================
-- Exercise 9 - Reconstruct Address Effective on Each Order Date
-- ============================================================
SELECT
    o.order_id,
    o.order_date,
    c.customer_name AS customer,
    a.street,
    a.city,
    a.state,
    a.postal_code
FROM orders o
JOIN customers c
    ON o.customer_id = c.customer_id
JOIN customer_address_history a
    ON o.customer_id = a.customer_id
   AND a.valid_from <= DATE(o.order_date)
   AND (a.valid_to > DATE(o.order_date) OR a.valid_to IS NULL)
ORDER BY o.order_id;

-- ============================================================
-- Exercise 10 - Find Overlapping Contract Rates
-- Avoid self-pairs and duplicate reversed pairs with rate_id < rate_id.
-- The interval comparison works with open-ended NULL valid_to values.
-- ============================================================
SELECT
    r1.customer_id,
    r1.rate_id AS rate_1,
    r1.hourly_rate AS rate_1_amount,
    r1.valid_from AS rate_1_from,
    r1.valid_to AS rate_1_to,
    r2.rate_id AS rate_2,
    r2.hourly_rate AS rate_2_amount,
    r2.valid_from AS rate_2_from,
    r2.valid_to AS rate_2_to
FROM legacy_contract_rates r1
JOIN legacy_contract_rates r2
    ON r1.customer_id = r2.customer_id
   AND r1.rate_id < r2.rate_id
   AND r1.valid_from < COALESCE(r2.valid_to, '9999-12-31')
   AND r2.valid_from < COALESCE(r1.valid_to, '9999-12-31')
ORDER BY r1.customer_id, r1.rate_id, r2.rate_id;

-- ============================================================
-- Exercise 13 - Order Status Audit Trigger
-- ============================================================
DROP TRIGGER IF EXISTS audit_order_status_changes;

DELIMITER $$

CREATE TRIGGER audit_order_status_changes
AFTER UPDATE ON orders
FOR EACH ROW
BEGIN
    IF NOT (OLD.status <=> NEW.status) THEN
        INSERT INTO order_status_audit
            (order_id, old_status, new_status, changed_at, changed_by)
        VALUES
            (NEW.order_id, OLD.status, NEW.status, CURRENT_TIMESTAMP, USER());
    END IF;
END$$

DELIMITER ;

-- ============================================================
-- Exercise 14 - Test the Order Status Trigger
-- Order 1001 starts as Pending in the supplied seed data.
-- Only Pending -> Processing and Processing -> Shipped should audit.
-- ============================================================
DELETE FROM order_status_audit
WHERE order_id = 1001;

UPDATE orders
SET status = 'Processing'
WHERE order_id = 1001;

-- Change another column without changing status.
UPDATE orders
SET total_amount = total_amount + 0.01
WHERE order_id = 1001;

-- Set the status to the same value again.
UPDATE orders
SET status = 'Processing'
WHERE order_id = 1001;

UPDATE orders
SET status = 'Shipped'
WHERE order_id = 1001;

SELECT *
FROM order_status_audit
WHERE order_id = 1001
ORDER BY changed_at, audit_id;

-- Optional check: should return 2 after the clean test above.
SELECT COUNT(*) AS expected_two_real_status_changes
FROM order_status_audit
WHERE order_id = 1001;

-- ============================================================
-- Exercise 15 - Complete Status Audit Timeline for Order 1001
-- ============================================================
SELECT
    audit_id,
    order_id,
    old_status,
    new_status,
    changed_at,
    changed_by
FROM order_status_audit
WHERE order_id = 1001
ORDER BY changed_at, audit_id;

-- ============================================================
-- Exercise 16 and Exercise 17 - Product Field-Level Audit
-- One trigger records price and active changes separately.
-- A change to both fields produces two rows.
-- ============================================================
DROP TRIGGER IF EXISTS audit_product_changes;

DELIMITER $$

CREATE TRIGGER audit_product_changes
AFTER UPDATE ON products
FOR EACH ROW
BEGIN
    IF NOT (OLD.price <=> NEW.price) THEN
        INSERT INTO product_change_audit
            (product_id, changed_field, old_value, new_value,
             changed_at, changed_by)
        VALUES
            (NEW.product_id, 'price',
             CAST(OLD.price AS CHAR), CAST(NEW.price AS CHAR),
             CURRENT_TIMESTAMP, USER());
    END IF;

    IF NOT (OLD.active <=> NEW.active) THEN
        INSERT INTO product_change_audit
            (product_id, changed_field, old_value, new_value,
             changed_at, changed_by)
        VALUES
            (NEW.product_id, 'active',
             CAST(OLD.active AS CHAR), CAST(NEW.active AS CHAR),
             CURRENT_TIMESTAMP, USER());
    END IF;
END$$

DELIMITER ;

-- Test: changing both fields should create two audit rows.
DELETE FROM product_change_audit
WHERE product_id = 201;

UPDATE products
SET price = 1024.99,
    active = FALSE
WHERE product_id = 201;

SELECT *
FROM product_change_audit
WHERE product_id = 201
ORDER BY changed_at, audit_id;

-- ============================================================
-- Exercise 18 - Meaningful Changes / No-op Test
-- This should NOT create another price audit row.
-- ============================================================
UPDATE products
SET price = price
WHERE product_id = 201;

SELECT *
FROM product_change_audit
WHERE product_id = 201
ORDER BY changed_at, audit_id;

-- ============================================================
-- Exercise 19 - Salary Change Transaction
-- Employee 3 receives $68,000 effective 2026-11-01.
--
-- Important: Run this section once on the original supplied seed data.
-- SELECT ... FOR UPDATE locks the current open history row.
-- ============================================================
START TRANSACTION;

SELECT salary_history_id, employee_id, salary, valid_from, valid_to
FROM employee_salary_history
WHERE employee_id = 3
  AND valid_to IS NULL
FOR UPDATE;

UPDATE employee_salary_history
SET valid_to = '2026-11-01'
WHERE employee_id = 3
  AND valid_to IS NULL;

INSERT INTO employee_salary_history
    (employee_id, salary, valid_from, valid_to, recorded_by)
VALUES
    (3, 68000.00, '2026-11-01', NULL, USER());

UPDATE employees
SET current_salary = 68000.00
WHERE employee_id = 3;

COMMIT;

-- Verify Exercise 19.
SELECT *
FROM employee_salary_history
WHERE employee_id = 3
ORDER BY valid_from;

SELECT employee_id, full_name, current_salary
FROM employees
WHERE employee_id = 3;

-- ============================================================
-- Exercise 21 - Payroll Snapshot on 2025-02-01
-- Detail rows
-- ============================================================
SELECT
    e.employee_id,
    e.full_name AS employee,
    h.salary
FROM employees e
JOIN employee_salary_history h
    ON e.employee_id = h.employee_id
WHERE h.valid_from <= '2025-02-01'
  AND (h.valid_to > '2025-02-01' OR h.valid_to IS NULL)
ORDER BY e.employee_id;

-- Total payroll for the same snapshot.
SELECT
    SUM(h.salary) AS total_payroll_2025_02_01
FROM employees e
JOIN employee_salary_history h
    ON e.employee_id = h.employee_id
WHERE h.valid_from <= '2025-02-01'
  AND (h.valid_to > '2025-02-01' OR h.valid_to IS NULL);

-- ============================================================
-- Exercise 22 - Salary Versions Becoming Effective by Year
-- ============================================================
SELECT
    YEAR(valid_from) AS effective_year,
    COUNT(*) AS salary_versions
FROM employee_salary_history
GROUP BY YEAR(valid_from)
ORDER BY effective_year;

-- ============================================================
-- Exercise 23 - Customers Who Moved
-- ============================================================
SELECT
    c.customer_name AS customer,
    COUNT(*) AS number_of_recorded_addresses,
    MIN(a.valid_from) AS earliest_effective_address_date,
    MAX(CASE WHEN a.valid_to IS NULL THEN a.city END) AS current_city
FROM customers c
JOIN customer_address_history a
    ON c.customer_id = a.customer_id
GROUP BY c.customer_id, c.customer_name
HAVING COUNT(*) > 1
ORDER BY c.customer_id;

-- ============================================================
-- Exercise 24 - Salary Gap Detection with LAG()
-- A gap exists when valid_from is AFTER the previous valid_to.
-- ============================================================
WITH salary_periods AS (
    SELECT
        salary_history_id,
        employee_id,
        salary,
        valid_from,
        valid_to,
        LAG(valid_to) OVER (
            PARTITION BY employee_id
            ORDER BY valid_from, salary_history_id
        ) AS previous_valid_to
    FROM employee_salary_history
)
SELECT
    employee_id,
    salary_history_id,
    salary,
    valid_from,
    valid_to,
    previous_valid_to
FROM salary_periods
WHERE previous_valid_to IS NOT NULL
  AND valid_from > previous_valid_to
ORDER BY employee_id, valid_from;

-- ============================================================
-- Exercise 25 - Salary Overlap Detection with LAG()
-- An overlap exists when valid_from is BEFORE previous valid_to.
-- ============================================================
WITH salary_periods AS (
    SELECT
        salary_history_id,
        employee_id,
        salary,
        valid_from,
        valid_to,
        LAG(valid_to) OVER (
            PARTITION BY employee_id
            ORDER BY valid_from, salary_history_id
        ) AS previous_valid_to
    FROM employee_salary_history
)
SELECT
    employee_id,
    salary_history_id,
    salary,
    valid_from,
    valid_to,
    previous_valid_to
FROM salary_periods
WHERE previous_valid_to IS NOT NULL
  AND valid_from < previous_valid_to
ORDER BY employee_id, valid_from;

-- ============================================================
-- End of Week 9 SQL Exercises
-- Exercises requiring written explanations are in the companion DOCX.
-- ============================================================
