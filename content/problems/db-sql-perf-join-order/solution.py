-- @schema
CREATE TABLE customers (
    id INTEGER PRIMARY KEY,
    name TEXT NOT NULL,
    country TEXT NOT NULL
);
CREATE TABLE orders (
    id INTEGER PRIMARY KEY,
    customer_id INTEGER NOT NULL REFERENCES customers (id),
    cents INTEGER NOT NULL
);
INSERT INTO customers VALUES
    (1, 'Ana', 'Spain'),
    (2, 'Ben', 'Malta'),
    (3, 'Cleo', 'France'),
    (4, 'Dan', 'France'),
    (5, 'Eli', 'Malta'),
    (6, 'Fay', 'Spain');
INSERT INTO orders VALUES
    (1, 3, 1250),
    (2, 2, 800),
    (3, 1, 4400),
    (4, 3, 990),
    (5, 5, 2300),
    (6, 4, 150),
    (7, 2, 3100),
    (8, 6, 760),
    (9, 3, 1800),
    (10, 1, 520);
-- @query
CREATE INDEX customers_by_country ON customers (country);
CREATE INDEX orders_by_customer ON orders (customer_id);

SELECT c.name, o.id AS order_id, o.cents
FROM customers AS c
JOIN orders AS o ON o.customer_id = c.id
WHERE c.country = 'Malta'
ORDER BY o.id;
