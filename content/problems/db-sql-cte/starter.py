-- @schema
CREATE TABLE orders (
    id INTEGER PRIMARY KEY,
    amount INTEGER NOT NULL
);
CREATE TABLE payments (
    id INTEGER PRIMARY KEY,
    order_id INTEGER NOT NULL,
    paid INTEGER NOT NULL
);
INSERT INTO orders VALUES (1, 300), (2, 80), (3, 40);
INSERT INTO payments VALUES
    (1, 1, 100),
    (2, 2, 50),
    (3, 1, 100),
    (4, 1, 100),
    (5, 77, 25);
-- @query
-- Columns: order_id, amount, paid, open
