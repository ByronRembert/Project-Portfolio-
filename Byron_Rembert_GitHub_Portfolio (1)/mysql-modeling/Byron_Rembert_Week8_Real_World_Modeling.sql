-- ============================================================
-- Week 8 Assignment: Data Modeling for Real-World Systems
-- Byron Rembert
-- MySQL 8+
--
-- Run week8_real_world_modeling_lab.sql first.
-- ============================================================

USE real_world_modeling_lab;

-- ============================================================
-- Part 1 - Relationship-Specific Data
-- ============================================================

-- Exercise 1 - Project Membership
/*
member_role, allocation_percent, and joined_at belong in project_members
because they describe a user's membership in a specific project. They do
not describe the user by themselves or the project by itself. For example,
the same user can have a different role and allocation on another project.
*/

-- Exercise 2 - Membership Query
SELECT
    p.project_name,
    u.full_name AS user_name,
    pm.member_role,
    pm.allocation_percent,
    pm.joined_at
FROM project_members AS pm
JOIN projects AS p
    ON p.project_id = pm.project_id
JOIN users AS u
    ON u.user_id = pm.user_id
ORDER BY p.project_name, pm.allocation_percent DESC;

-- Exercise 3 - User Workload
SELECT
    u.full_name AS user_name,
    COUNT(pm.project_id) AS number_of_projects,
    COALESCE(SUM(pm.allocation_percent), 0) AS total_allocation_percent,
    CASE
        WHEN COALESCE(SUM(pm.allocation_percent), 0) > 100 THEN 'Over 100%'
        ELSE '100% or less'
    END AS workload_status
FROM users AS u
LEFT JOIN project_members AS pm
    ON pm.user_id = u.user_id
LEFT JOIN projects AS p
    ON p.project_id = pm.project_id
   AND p.project_status IN ('Active', 'Planning')
GROUP BY u.user_id, u.full_name
ORDER BY total_allocation_percent DESC, u.full_name;

-- Only users whose Active/Planning allocation exceeds 100%.
SELECT
    u.full_name AS user_name,
    COUNT(pm.project_id) AS number_of_projects,
    SUM(pm.allocation_percent) AS total_allocation_percent
FROM users AS u
JOIN project_members AS pm
    ON pm.user_id = u.user_id
JOIN projects AS p
    ON p.project_id = pm.project_id
WHERE p.project_status IN ('Active', 'Planning')
GROUP BY u.user_id, u.full_name
HAVING SUM(pm.allocation_percent) > 100;

-- ============================================================
-- Part 2 - Hierarchical Data
-- ============================================================

-- Exercise 4 - Category Tree
WITH RECURSIVE category_tree AS (
    SELECT
        category_id,
        category_name,
        parent_category_id,
        0 AS hierarchy_depth
    FROM categories
    WHERE parent_category_id IS NULL

    UNION ALL

    SELECT
        c.category_id,
        c.category_name,
        c.parent_category_id,
        ct.hierarchy_depth + 1
    FROM categories AS c
    JOIN category_tree AS ct
        ON c.parent_category_id = ct.category_id
)
SELECT
    category_id,
    category_name,
    parent_category_id,
    hierarchy_depth
FROM category_tree
ORDER BY category_id;

-- Exercise 5 - Category Path
WITH RECURSIVE category_paths AS (
    SELECT
        category_id,
        category_name,
        parent_category_id,
        0 AS hierarchy_depth,
        CAST(category_name AS CHAR(1000)) AS full_path
    FROM categories
    WHERE parent_category_id IS NULL

    UNION ALL

    SELECT
        c.category_id,
        c.category_name,
        c.parent_category_id,
        cp.hierarchy_depth + 1,
        CONCAT(cp.full_path, ' > ', c.category_name)
    FROM categories AS c
    JOIN category_paths AS cp
        ON c.parent_category_id = cp.category_id
)
SELECT
    category_name,
    hierarchy_depth,
    full_path
FROM category_paths
ORDER BY full_path;

-- Exercise 6 - Products Under the Technology Branch
WITH RECURSIVE technology_branch AS (
    SELECT
        category_id,
        category_name,
        parent_category_id
    FROM categories
    WHERE category_name = 'Technology'
      AND parent_category_id IS NULL

    UNION ALL

    SELECT
        c.category_id,
        c.category_name,
        c.parent_category_id
    FROM categories AS c
    JOIN technology_branch AS tb
        ON c.parent_category_id = tb.category_id
)
SELECT
    p.product_id,
    p.product_name,
    p.sku,
    c.category_name
FROM products AS p
JOIN categories AS c
    ON c.category_id = p.category_id
JOIN technology_branch AS tb
    ON tb.category_id = p.category_id
ORDER BY p.product_name;

-- Exercise 7 - Hierarchy Integrity
/*
If a category is its own parent, or categories form a two-category or longer
cycle, a recursive traversal can keep revisiting the same rows. This can
produce incorrect paths, fail to represent a true tree, or hit recursion limits.

A direct self-parent can be blocked with a CHECK constraint such as:
CHECK (parent_category_id IS NULL OR parent_category_id <> category_id)

Longer cycles require more than that simple CHECK. The application or a
stored procedure/trigger can walk the proposed parent chain before an
insert/update and reject the change if the current category is encountered.
Recursive CTE checks can also be used to detect cycles during validation.
*/

-- ============================================================
-- Part 3 - Polymorphic Relationships
-- ============================================================

-- Exercise 8 - Analyze legacy_attachments
/*
1. (target_type, target_id) is attractive because one table can point at
   several kinds of records without making a separate relationship table
   for every type.
2. One ordinary foreign key cannot make target_id reference customers for
   some rows and orders for other rows. A foreign key has one defined
   parent table/column target.
3. The ('order', 99999, ...) row can exist even though order 99999 does not
   exist. That shows that the database cannot enforce the intended parent.
*/

-- Exercise 9 - Separate Association Tables
DROP TABLE IF EXISTS customer_attachments;
DROP TABLE IF EXISTS order_attachments;
DROP TABLE IF EXISTS attachments;

CREATE TABLE attachments (
    attachment_id INT PRIMARY KEY AUTO_INCREMENT,
    file_name VARCHAR(255) NOT NULL,
    uploaded_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP
) ENGINE=InnoDB;

CREATE TABLE customer_attachments (
    customer_id INT NOT NULL,
    attachment_id INT NOT NULL,
    PRIMARY KEY (customer_id, attachment_id),
    FOREIGN KEY (customer_id)
        REFERENCES customers(customer_id)
        ON DELETE CASCADE,
    FOREIGN KEY (attachment_id)
        REFERENCES attachments(attachment_id)
        ON DELETE CASCADE
) ENGINE=InnoDB;

CREATE TABLE order_attachments (
    order_id INT NOT NULL,
    attachment_id INT NOT NULL,
    PRIMARY KEY (order_id, attachment_id),
    FOREIGN KEY (order_id)
        REFERENCES orders(order_id)
        ON DELETE CASCADE,
    FOREIGN KEY (attachment_id)
        REFERENCES attachments(attachment_id)
        ON DELETE CASCADE
) ENGINE=InnoDB;

-- Example migration of valid legacy rows. The orphan order 99999 is skipped.
INSERT INTO attachments (attachment_id, file_name, uploaded_at)
SELECT attachment_id, file_name, uploaded_at
FROM legacy_attachments;

INSERT INTO customer_attachments (customer_id, attachment_id)
SELECT la.target_id, la.attachment_id
FROM legacy_attachments AS la
JOIN customers AS c
    ON c.customer_id = la.target_id
WHERE la.target_type = 'customer';

INSERT INTO order_attachments (order_id, attachment_id)
SELECT la.target_id, la.attachment_id
FROM legacy_attachments AS la
JOIN orders AS o
    ON o.order_id = la.target_id
WHERE la.target_type = 'order';

-- Exercise 10 - Shared Supertype Alternative
DROP TABLE IF EXISTS entity_attachments;
DROP TABLE IF EXISTS order_entities;
DROP TABLE IF EXISTS customer_entities;
DROP TABLE IF EXISTS shared_attachments;
DROP TABLE IF EXISTS entities;

CREATE TABLE entities (
    entity_id INT PRIMARY KEY AUTO_INCREMENT,
    entity_type ENUM('customer', 'order') NOT NULL
) ENGINE=InnoDB;

CREATE TABLE customer_entities (
    customer_id INT PRIMARY KEY,
    entity_id INT NOT NULL UNIQUE,
    FOREIGN KEY (customer_id)
        REFERENCES customers(customer_id)
        ON DELETE CASCADE,
    FOREIGN KEY (entity_id)
        REFERENCES entities(entity_id)
        ON DELETE CASCADE
) ENGINE=InnoDB;

CREATE TABLE order_entities (
    order_id INT PRIMARY KEY,
    entity_id INT NOT NULL UNIQUE,
    FOREIGN KEY (order_id)
        REFERENCES orders(order_id)
        ON DELETE CASCADE,
    FOREIGN KEY (entity_id)
        REFERENCES entities(entity_id)
        ON DELETE CASCADE
) ENGINE=InnoDB;

CREATE TABLE shared_attachments (
    attachment_id INT PRIMARY KEY AUTO_INCREMENT,
    file_name VARCHAR(255) NOT NULL,
    uploaded_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP
) ENGINE=InnoDB;

CREATE TABLE entity_attachments (
    entity_id INT NOT NULL,
    attachment_id INT NOT NULL,
    PRIMARY KEY (entity_id, attachment_id),
    FOREIGN KEY (entity_id)
        REFERENCES entities(entity_id)
        ON DELETE CASCADE,
    FOREIGN KEY (attachment_id)
        REFERENCES shared_attachments(attachment_id)
        ON DELETE CASCADE
) ENGINE=InnoDB;

/*
Comparison:
- Both designs can enforce referential integrity.
- Separate association tables are easier to understand and usually need
  fewer abstraction joins for a known entity type.
- A shared supertype makes it easier to add another attachable entity type
  because attachments keep referencing the same entities table.
- The shared-supertype design adds insert/delete work because the entity row
  and subtype mapping must stay synchronized with the customer/order row.
*/

-- ============================================================
-- Part 4 - Flexible Attributes
-- ============================================================

-- Exercise 11 - EAV Analysis
/*
EAV stores every value as a general attribute_value, so numeric, Boolean,
and text types are harder to enforce. Validation is also harder because
different attributes need different rules. Numeric range searches may need
casts, which can hurt indexing and performance. Required attributes are not
obvious from the table definition, and reports often require repeated joins,
conditional aggregation, or pivots to turn attribute rows back into columns.
*/

-- Exercise 12 - JSON Queries

-- 12.1 Laptop products with RAM amount.
SELECT
    product_id,
    product_name,
    JSON_UNQUOTE(JSON_EXTRACT(metadata, '$.ram_gb')) AS ram_gb
FROM products
WHERE product_name LIKE '%Laptop%'
  AND JSON_EXTRACT(metadata, '$.ram_gb') IS NOT NULL;

-- 12.2 Products whose metadata contains a ports property.
SELECT
    product_id,
    product_name,
    JSON_EXTRACT(metadata, '$.ports') AS ports
FROM products
WHERE JSON_CONTAINS_PATH(metadata, 'one', '$.ports');

-- 12.3 Motorized value for the standing desk.
SELECT
    product_id,
    product_name,
    JSON_EXTRACT(metadata, '$.motorized') AS motorized
FROM products
WHERE product_name = 'Standing Desk';

-- Exercise 13 - Choose a Model
/*
1. Product SKU: normal column. It is common, required, unique, and searchable.
2. Current price: normal column. It needs a numeric type, validation, sorting,
   range searches, and normal reporting.
3. Manufacturer foreign key: normal column. A real foreign key should enforce
   the relationship.
4. Rare category-specific technical specifications: JSON. The fields vary by
   category and many products would otherwise have sparse NULL columns.
5. Legally required serial number: normal column. It should have a defined
   type and can be made NOT NULL/UNIQUE as required.
6. Experimental metadata from an external API: JSON. The shape may change,
   so JSON allows flexibility without constant schema changes.
*/

-- ============================================================
-- Part 5 - Evolving Requirements
-- ============================================================

-- Exercise 14 - Redesign
DROP TABLE IF EXISTS product_categories;

CREATE TABLE product_categories (
    product_id INT NOT NULL,
    category_id INT NOT NULL,
    PRIMARY KEY (product_id, category_id),
    FOREIGN KEY (product_id)
        REFERENCES products(product_id)
        ON DELETE CASCADE,
    FOREIGN KEY (category_id)
        REFERENCES categories(category_id)
        ON DELETE RESTRICT
) ENGINE=InnoDB;

-- Exercise 15 - Phased Migration

-- Phase 1: Create product_categories.
-- (Created above.)

-- Phase 2: Backfill from products.category_id.
INSERT IGNORE INTO product_categories (product_id, category_id)
SELECT product_id, category_id
FROM products
WHERE category_id IS NOT NULL;

-- Phase 3: Verify every product received at least one category.
SELECT
    p.product_id,
    p.product_name
FROM products AS p
LEFT JOIN product_categories AS pc
    ON pc.product_id = p.product_id
WHERE pc.product_id IS NULL;

/*
Phase 4: Temporarily support both structures.
During the transition, the application can read from product_categories while
also keeping products.category_id populated as the legacy/primary category.
New writes should update both structures in the same transaction until every
application component has moved to the junction table.
*/

-- Phase 5: Remove/deprecate the old column only after the application migration.
-- Run these statements only after all application code uses product_categories.
-- ALTER TABLE products DROP FOREIGN KEY <actual_products_category_fk_name>;
-- ALTER TABLE products DROP COLUMN category_id;
-- The exact generated FK name should be confirmed with SHOW CREATE TABLE products.

-- Exercise 16 - Migration Verification

-- Products with no category in the new table.
SELECT
    p.product_id,
    p.product_name
FROM products AS p
LEFT JOIN product_categories AS pc
    ON pc.product_id = p.product_id
WHERE pc.product_id IS NULL;

-- Duplicate product/category relationships.
-- The primary key prevents new duplicates, but this query verifies the data.
SELECT
    product_id,
    category_id,
    COUNT(*) AS relationship_count
FROM product_categories
GROUP BY product_id, category_id
HAVING COUNT(*) > 1;

-- Differences between the old category and the migrated relationship.
SELECT
    p.product_id,
    p.product_name,
    p.category_id AS old_category_id
FROM products AS p
LEFT JOIN product_categories AS pc
    ON pc.product_id = p.product_id
   AND pc.category_id = p.category_id
WHERE p.category_id IS NOT NULL
  AND pc.product_id IS NULL;

-- ============================================================
-- Part 6 - Referential Actions
-- ============================================================

-- Exercise 17
/*
1. Project -> project_members: CASCADE. Membership rows have no meaning after
   the project is deleted.
2. User -> project_members: RESTRICT. A user deletion should be deliberate so
   historical/project responsibility is not silently lost. Memberships can be
   removed or reassigned first.
3. Category -> child categories: RESTRICT. Deleting a parent should not
   silently delete an entire category subtree. Reparent/delete children first.
4. Order -> order_attachments: CASCADE on the association rows. Deleting an
   order removes its links, but does not have to delete the attachment file
   record if it may be shared elsewhere.
5. Attachment -> order_attachments: CASCADE. If an attachment is intentionally
   deleted, its relationship rows should be cleaned up automatically.
*/

-- ============================================================
-- Part 7 - Schema Change Analysis
-- ============================================================

-- Exercise 18 - Large Table Change
/*
For an 80-million-row products table, first check the exact MySQL 8 version
because supported online/instant DDL behavior depends on version and operation.
Use MySQL documentation and a staging copy to determine whether ADD COLUMN can
use ALGORITHM=INSTANT or requires INPLACE/COPY/table rebuild behavior.

Also test whether concurrent reads/writes remain available and how long the
operation waits for or holds metadata locks. Plan deployment for low-risk
traffic, monitor disk space/replication/locks, and have a rollback plan. A
rollback may be a separate ALTER or a forward fix rather than expecting a
large DDL operation to reverse instantly.
*/

-- Exercise 19 - Required Manufacturer

-- Phase 1: Add the new structure as nullable.
CREATE TABLE IF NOT EXISTS manufacturers (
    manufacturer_id INT PRIMARY KEY AUTO_INCREMENT,
    manufacturer_name VARCHAR(120) NOT NULL UNIQUE
) ENGINE=InnoDB;

-- Run once when manufacturer_id does not already exist:
-- ALTER TABLE products ADD COLUMN manufacturer_id INT NULL;

-- Phase 2: Backfill.
-- Example only: create real manufacturer rows and map products to the correct ID.
-- UPDATE products
-- SET manufacturer_id = <correct_manufacturer_id>
-- WHERE <matching_rule>;

-- Phase 3: Validate that no products remain without a manufacturer.
-- SELECT product_id, product_name
-- FROM products
-- WHERE manufacturer_id IS NULL;

-- Phase 4: Deploy application code that always supplies manufacturer_id.

-- Phase 5: Enforce the foreign key and NOT NULL only after validation succeeds.
-- ALTER TABLE products
--   ADD CONSTRAINT fk_products_manufacturer
--   FOREIGN KEY (manufacturer_id)
--   REFERENCES manufacturers(manufacturer_id)
--   ON DELETE RESTRICT;
--
-- ALTER TABLE products
--   MODIFY manufacturer_id INT NOT NULL;

-- ============================================================
-- Part 8 - Real-World Modeling Scenario
-- ============================================================

-- Exercise 20 - Support-System Design and DDL

CREATE TABLE support_tickets (
    ticket_id INT PRIMARY KEY AUTO_INCREMENT,
    subject VARCHAR(200) NOT NULL,
    ticket_status ENUM('Open','In Progress','Resolved','Closed')
        NOT NULL DEFAULT 'Open',
    priority ENUM('Low','Normal','High','Urgent')
        NOT NULL DEFAULT 'Normal',
    created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
    ticket_metadata JSON NULL
) ENGINE=InnoDB;

-- A ticket may relate to a customer, an order, or both.
CREATE TABLE ticket_customers (
    ticket_id INT NOT NULL,
    customer_id INT NOT NULL,
    PRIMARY KEY (ticket_id, customer_id),
    FOREIGN KEY (ticket_id)
        REFERENCES support_tickets(ticket_id)
        ON DELETE CASCADE,
    FOREIGN KEY (customer_id)
        REFERENCES customers(customer_id)
        ON DELETE RESTRICT
) ENGINE=InnoDB;

CREATE TABLE ticket_orders (
    ticket_id INT NOT NULL,
    order_id INT NOT NULL,
    PRIMARY KEY (ticket_id, order_id),
    FOREIGN KEY (ticket_id)
        REFERENCES support_tickets(ticket_id)
        ON DELETE CASCADE,
    FOREIGN KEY (order_id)
        REFERENCES orders(order_id)
        ON DELETE RESTRICT
) ENGINE=InnoDB;

-- Multiple users may work on a ticket with relationship-specific roles.
CREATE TABLE ticket_assignments (
    ticket_id INT NOT NULL,
    user_id INT NOT NULL,
    assignment_role VARCHAR(60) NOT NULL,
    assigned_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
    PRIMARY KEY (ticket_id, user_id),
    FOREIGN KEY (ticket_id)
        REFERENCES support_tickets(ticket_id)
        ON DELETE CASCADE,
    FOREIGN KEY (user_id)
        REFERENCES users(user_id)
        ON DELETE RESTRICT
) ENGINE=InnoDB;

-- Comments can reply to another comment on the same ticket.
CREATE TABLE ticket_comments (
    comment_id INT PRIMARY KEY AUTO_INCREMENT,
    ticket_id INT NOT NULL,
    user_id INT NULL,
    parent_comment_id INT NULL,
    comment_text TEXT NOT NULL,
    created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
    UNIQUE (comment_id, ticket_id),
    FOREIGN KEY (ticket_id)
        REFERENCES support_tickets(ticket_id)
        ON DELETE CASCADE,
    FOREIGN KEY (user_id)
        REFERENCES users(user_id)
        ON DELETE SET NULL,
    FOREIGN KEY (parent_comment_id, ticket_id)
        REFERENCES ticket_comments(comment_id, ticket_id)
        ON DELETE CASCADE
) ENGINE=InnoDB;

-- Attachment metadata is stored once.
CREATE TABLE support_attachments (
    attachment_id INT PRIMARY KEY AUTO_INCREMENT,
    file_name VARCHAR(255) NOT NULL,
    uploaded_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP
) ENGINE=InnoDB;

-- Separate association table gives enforceable FKs.
CREATE TABLE ticket_attachments (
    ticket_id INT NOT NULL,
    attachment_id INT NOT NULL,
    PRIMARY KEY (ticket_id, attachment_id),
    FOREIGN KEY (ticket_id)
        REFERENCES support_tickets(ticket_id)
        ON DELETE CASCADE,
    FOREIGN KEY (attachment_id)
        REFERENCES support_attachments(attachment_id)
        ON DELETE CASCADE
) ENGINE=InnoDB;

/*
Exercise 21 - Design Defense

The ticket/customer and ticket/order relationships use junction tables so the
same ticket can relate to both kinds of records while keeping real foreign
keys. ticket_assignments is also a junction table because many users can work
on many tickets, and assignment_role belongs to that relationship.

ticket_comments uses parent_comment_id to create an adjacency-list reply tree.
A NULL parent means a top-level comment. The composite self-reference also
helps ensure that a reply points to a comment from the same ticket.

Attachments use a dedicated attachment table plus ticket_attachments. This
keeps file metadata in one place and gives enforceable foreign keys. If a new
attachable entity such as a project is added later, a project_attachments
junction table can be added without weakening referential integrity.

Ticket metadata uses JSON because ticket-specific fields may evolve and may
not apply to every ticket. Important fields used for core rules and reporting,
such as status, priority, subject, and timestamps, remain normal columns.
*/
