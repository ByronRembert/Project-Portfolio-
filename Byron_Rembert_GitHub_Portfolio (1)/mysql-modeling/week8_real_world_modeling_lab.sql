-- ============================================================
-- Week 8 Sample Database
-- Data Modeling for Real-World Systems
-- MySQL 8+
-- ============================================================

DROP DATABASE IF EXISTS real_world_modeling_lab;
CREATE DATABASE real_world_modeling_lab;
USE real_world_modeling_lab;

CREATE TABLE users (
    user_id INT PRIMARY KEY AUTO_INCREMENT,
    full_name VARCHAR(100) NOT NULL,
    email VARCHAR(120) NOT NULL UNIQUE
) ENGINE=InnoDB;

CREATE TABLE projects (
    project_id INT PRIMARY KEY AUTO_INCREMENT,
    project_name VARCHAR(120) NOT NULL,
    project_status ENUM('Planning','Active','On Hold','Completed') NOT NULL DEFAULT 'Planning',
    created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP
) ENGINE=InnoDB;

CREATE TABLE project_members (
    project_id INT NOT NULL,
    user_id INT NOT NULL,
    member_role VARCHAR(50) NOT NULL,
    allocation_percent DECIMAL(5,2) NOT NULL DEFAULT 100.00,
    joined_at DATE NOT NULL,
    PRIMARY KEY (project_id,user_id),
    FOREIGN KEY (project_id) REFERENCES projects(project_id) ON DELETE CASCADE,
    FOREIGN KEY (user_id) REFERENCES users(user_id) ON DELETE RESTRICT,
    CHECK (allocation_percent >= 0 AND allocation_percent <= 100)
) ENGINE=InnoDB;

CREATE TABLE categories (
    category_id INT PRIMARY KEY AUTO_INCREMENT,
    category_name VARCHAR(100) NOT NULL,
    parent_category_id INT NULL,
    UNIQUE(parent_category_id,category_name),
    FOREIGN KEY (parent_category_id) REFERENCES categories(category_id) ON DELETE RESTRICT
) ENGINE=InnoDB;

CREATE TABLE products (
    product_id INT PRIMARY KEY AUTO_INCREMENT,
    category_id INT NOT NULL,
    product_name VARCHAR(120) NOT NULL,
    sku VARCHAR(40) NOT NULL UNIQUE,
    price DECIMAL(10,2) NOT NULL,
    metadata JSON NULL,
    FOREIGN KEY (category_id) REFERENCES categories(category_id) ON DELETE RESTRICT,
    CHECK (price >= 0)
) ENGINE=InnoDB;

CREATE TABLE customers (
    customer_id INT PRIMARY KEY AUTO_INCREMENT,
    customer_name VARCHAR(120) NOT NULL,
    email VARCHAR(120) NOT NULL UNIQUE
) ENGINE=InnoDB;

CREATE TABLE orders (
    order_id INT PRIMARY KEY AUTO_INCREMENT,
    customer_id INT NOT NULL,
    order_date DATE NOT NULL,
    status ENUM('Pending','Processing','Completed','Cancelled') NOT NULL DEFAULT 'Pending',
    FOREIGN KEY (customer_id) REFERENCES customers(customer_id) ON DELETE RESTRICT
) ENGINE=InnoDB;

-- Deliberately weak polymorphic-style design for analysis.
CREATE TABLE legacy_attachments (
    attachment_id INT PRIMARY KEY AUTO_INCREMENT,
    target_type ENUM('customer','order') NOT NULL,
    target_id INT NOT NULL,
    file_name VARCHAR(255) NOT NULL,
    uploaded_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP
) ENGINE=InnoDB;

-- Legacy EAV-style product attributes.
CREATE TABLE legacy_product_attributes (
    product_id INT NOT NULL,
    attribute_name VARCHAR(80) NOT NULL,
    attribute_value VARCHAR(255) NOT NULL,
    PRIMARY KEY (product_id,attribute_name),
    FOREIGN KEY (product_id) REFERENCES products(product_id) ON DELETE CASCADE
) ENGINE=InnoDB;

INSERT INTO users(full_name,email) VALUES
('Alex Morgan','alex@example.test'),
('Taylor Brooks','taylor@example.test'),
('Jordan Lee','jordan@example.test'),
('Casey Rivera','casey@example.test'),
('Jamie Cooper','jamie@example.test');

INSERT INTO projects(project_name,project_status) VALUES
('Customer Portal','Active'),
('Inventory Redesign','Planning'),
('Mobile Ordering','On Hold');

INSERT INTO project_members VALUES
(1,1,'Project Lead',50.00,'2026-01-10'),
(1,2,'Backend Developer',75.00,'2026-01-15'),
(1,3,'Data Analyst',25.00,'2026-02-01'),
(2,3,'Project Lead',60.00,'2026-03-01'),
(2,4,'Database Developer',80.00,'2026-03-05'),
(3,2,'Technical Lead',20.00,'2026-04-10'),
(3,5,'Mobile Developer',40.00,'2026-04-12');

INSERT INTO categories(category_name,parent_category_id) VALUES
('Technology',NULL),
('Office',NULL);

INSERT INTO categories(category_name,parent_category_id) VALUES
('Computers',1),
('Networking',1),
('Furniture',2),
('Supplies',2);

INSERT INTO categories(category_name,parent_category_id) VALUES
('Laptops',3),
('Desktops',3),
('Routers',4),
('Switches',4),
('Desks',5),
('Chairs',5);

INSERT INTO products(category_id,product_name,sku,price,metadata) VALUES
(7,'Laptop Air 13','LAP-AIR-13',999.99,JSON_OBJECT('ram_gb',16,'storage_gb',512,'color','silver')),
(8,'Workstation Tower','DESK-WS-01',1499.99,JSON_OBJECT('ram_gb',32,'storage_gb',2000)),
(9,'WiFi 6 Router','NET-RTR-06',179.99,JSON_OBJECT('wifi_standard','802.11ax','ports',4)),
(10,'Managed 24-Port Switch','NET-SW-24',329.99,JSON_OBJECT('ports',24,'managed',true)),
(11,'Standing Desk','OFF-DESK-01',549.99,JSON_OBJECT('width_in',60,'motorized',true)),
(12,'Ergonomic Chair','OFF-CHR-01',299.99,JSON_OBJECT('material','mesh','adjustable',true));

INSERT INTO customers(customer_name,email) VALUES
('Acme Consulting','purchasing@acme.test'),
('Coastal Design Group','orders@coastal.test'),
('Grand Strand Media','office@grandstrand.test');

INSERT INTO orders(customer_id,order_date,status) VALUES
(1,'2026-08-15','Completed'),
(1,'2026-09-01','Processing'),
(2,'2026-09-12','Pending'),
(3,'2026-09-20','Completed');

INSERT INTO legacy_attachments(target_type,target_id,file_name) VALUES
('customer',1,'acme_tax_certificate.pdf'),
('order',1,'purchase_order_1001.pdf'),
('order',2,'shipping_instructions.pdf'),
('customer',3,'credit_application.pdf'),
('order',99999,'orphan_example.pdf');

INSERT INTO legacy_product_attributes VALUES
(1,'screen_size','13'),
(1,'touchscreen','false'),
(2,'gpu','RTX-class'),
(3,'vpn_support','true'),
(4,'poe','true'),
(5,'finish','walnut'),
(6,'lumbar_support','true');

SELECT * FROM project_members;
SELECT * FROM categories ORDER BY category_id;
SELECT product_id,product_name,metadata FROM products;
SELECT * FROM legacy_attachments;
SELECT * FROM legacy_product_attributes;
