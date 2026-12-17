-- ============================================================
-- Week 9 Sample Database
-- Temporal Data, Audit Trails, and Change Tracking
-- MySQL 8+
-- ============================================================

DROP DATABASE IF EXISTS temporal_lab;
CREATE DATABASE temporal_lab;
USE temporal_lab;

CREATE TABLE departments (
    department_id INT PRIMARY KEY,
    department_name VARCHAR(100) NOT NULL UNIQUE
) ENGINE=InnoDB;

CREATE TABLE employees (
    employee_id INT PRIMARY KEY,
    full_name VARCHAR(100) NOT NULL,
    department_id INT NOT NULL,
    current_salary DECIMAL(10,2) NOT NULL,
    hired_date DATE NOT NULL,
    updated_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP
        ON UPDATE CURRENT_TIMESTAMP,
    FOREIGN KEY (department_id) REFERENCES departments(department_id)
) ENGINE=InnoDB;

CREATE TABLE employee_salary_history (
    salary_history_id BIGINT PRIMARY KEY AUTO_INCREMENT,
    employee_id INT NOT NULL,
    salary DECIMAL(10,2) NOT NULL,
    valid_from DATE NOT NULL,
    valid_to DATE NULL,
    recorded_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
    recorded_by VARCHAR(100) NOT NULL,
    FOREIGN KEY (employee_id) REFERENCES employees(employee_id),
    CHECK (valid_to IS NULL OR valid_to > valid_from)
) ENGINE=InnoDB;

CREATE INDEX idx_salary_history_employee_period
ON employee_salary_history(employee_id, valid_from, valid_to);

CREATE TABLE customers (
    customer_id INT PRIMARY KEY,
    customer_name VARCHAR(120) NOT NULL,
    email VARCHAR(120) NOT NULL UNIQUE,
    updated_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP
        ON UPDATE CURRENT_TIMESTAMP
) ENGINE=InnoDB;

CREATE TABLE customer_address_history (
    address_history_id BIGINT PRIMARY KEY AUTO_INCREMENT,
    customer_id INT NOT NULL,
    street VARCHAR(150) NOT NULL,
    city VARCHAR(80) NOT NULL,
    state CHAR(2) NOT NULL,
    postal_code VARCHAR(15) NOT NULL,
    valid_from DATE NOT NULL,
    valid_to DATE NULL,
    recorded_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (customer_id) REFERENCES customers(customer_id),
    CHECK (valid_to IS NULL OR valid_to > valid_from)
) ENGINE=InnoDB;

CREATE INDEX idx_address_customer_period
ON customer_address_history(customer_id, valid_from, valid_to);

CREATE TABLE orders (
    order_id INT PRIMARY KEY,
    customer_id INT NOT NULL,
    order_date DATETIME NOT NULL,
    status ENUM('Pending','Processing','Shipped','Completed','Cancelled') NOT NULL,
    total_amount DECIMAL(10,2) NOT NULL,
    updated_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP
        ON UPDATE CURRENT_TIMESTAMP,
    FOREIGN KEY (customer_id) REFERENCES customers(customer_id)
) ENGINE=InnoDB;

CREATE TABLE order_status_audit (
    audit_id BIGINT PRIMARY KEY AUTO_INCREMENT,
    order_id INT NOT NULL,
    old_status VARCHAR(20) NOT NULL,
    new_status VARCHAR(20) NOT NULL,
    changed_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
    changed_by VARCHAR(100) NOT NULL,
    FOREIGN KEY (order_id) REFERENCES orders(order_id)
) ENGINE=InnoDB;

CREATE TABLE products (
    product_id INT PRIMARY KEY,
    product_name VARCHAR(120) NOT NULL,
    price DECIMAL(10,2) NOT NULL,
    active BOOLEAN NOT NULL DEFAULT TRUE,
    updated_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP
        ON UPDATE CURRENT_TIMESTAMP
) ENGINE=InnoDB;

CREATE TABLE product_change_audit (
    audit_id BIGINT PRIMARY KEY AUTO_INCREMENT,
    product_id INT NOT NULL,
    changed_field VARCHAR(50) NOT NULL,
    old_value VARCHAR(255),
    new_value VARCHAR(255),
    changed_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
    changed_by VARCHAR(100) NOT NULL,
    FOREIGN KEY (product_id) REFERENCES products(product_id)
) ENGINE=InnoDB;

INSERT INTO departments VALUES
(10,'Sales'),
(20,'Operations'),
(30,'Finance');

INSERT INTO employees(employee_id,full_name,department_id,current_salary,hired_date) VALUES
(1,'Jordan Lee',10,78000.00,'2023-02-15'),
(2,'Casey Rivera',20,92000.00,'2022-06-01'),
(3,'Morgan Price',10,64000.00,'2024-01-10'),
(4,'Alex Morgan',30,87000.00,'2021-11-05');

INSERT INTO employee_salary_history
(employee_id,salary,valid_from,valid_to,recorded_at,recorded_by) VALUES
(1,65000.00,'2023-02-15','2024-01-01','2023-02-15 09:00:00','hr_import'),
(1,70000.00,'2024-01-01','2025-07-01','2024-01-02 10:15:00','hr_admin'),
(1,78000.00,'2025-07-01',NULL,'2025-07-03 08:30:00','hr_admin'),
(2,80000.00,'2022-06-01','2024-06-01','2022-06-01 09:00:00','hr_import'),
(2,86000.00,'2024-06-01','2026-01-01','2024-06-03 09:00:00','hr_admin'),
(2,92000.00,'2026-01-01',NULL,'2026-01-05 11:00:00','hr_admin'),
(3,60000.00,'2024-01-10','2025-09-01','2024-01-10 09:00:00','hr_import'),
(3,64000.00,'2025-09-01',NULL,'2025-09-02 14:00:00','hr_admin'),
(4,72000.00,'2021-11-05','2023-01-01','2021-11-05 08:30:00','hr_import'),
(4,79000.00,'2023-01-01','2025-01-01','2023-01-04 12:00:00','hr_admin'),
(4,87000.00,'2025-01-01',NULL,'2025-01-06 10:00:00','hr_admin');

INSERT INTO customers(customer_id,customer_name,email) VALUES
(101,'Emma Carter','emma@example.test'),
(102,'Liam Brooks','liam@example.test'),
(103,'Olivia Turner','olivia@example.test');

INSERT INTO customer_address_history
(customer_id,street,city,state,postal_code,valid_from,valid_to) VALUES
(101,'100 Ocean Blvd','Myrtle Beach','SC','29577','2024-01-01','2025-06-15'),
(101,'500 Market Common Dr','Myrtle Beach','SC','29577','2025-06-15',NULL),
(102,'25 River Rd','Wilmington','NC','28401','2024-03-01',NULL),
(103,'10 Main St','Conway','SC','29526','2023-08-01','2026-02-01'),
(103,'88 Church St','Conway','SC','29526','2026-02-01',NULL);

INSERT INTO orders(order_id,customer_id,order_date,status,total_amount) VALUES
(1001,101,'2026-09-01 10:00:00','Pending',129.50),
(1002,101,'2026-09-03 14:15:00','Completed',875.00),
(1003,102,'2026-09-05 09:45:00','Shipped',420.00),
(1004,103,'2026-09-08 16:30:00','Processing',199.99);

INSERT INTO products(product_id,product_name,price,active) VALUES
(201,'Laptop Air 13',999.99,TRUE),
(202,'Wireless Mouse',39.99,TRUE),
(203,'Standing Desk',549.99,TRUE);

CREATE TABLE legacy_contract_rates (
    rate_id INT PRIMARY KEY,
    customer_id INT NOT NULL,
    hourly_rate DECIMAL(10,2) NOT NULL,
    valid_from DATE NOT NULL,
    valid_to DATE NULL,
    CHECK (valid_to IS NULL OR valid_to > valid_from)
) ENGINE=InnoDB;

INSERT INTO legacy_contract_rates VALUES
(1,101,125.00,'2026-01-01','2026-07-01'),
(2,101,140.00,'2026-06-15','2026-12-31'),
(3,101,150.00,'2026-12-31',NULL),
(4,102,110.00,'2026-01-01',NULL);

-- No triggers are created here. Students create them in the assignment.

SELECT * FROM employee_salary_history ORDER BY employee_id,valid_from;
SELECT * FROM customer_address_history ORDER BY customer_id,valid_from;
SELECT * FROM legacy_contract_rates ORDER BY customer_id,valid_from;
