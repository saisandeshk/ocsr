-- @schema
CREATE TABLE orders (
    id INTEGER PRIMARY KEY,
    customer TEXT NOT NULL,
    amount INTEGER NOT NULL,
    status TEXT NOT NULL
);
INSERT INTO orders VALUES
    (1, 'Ada', 60, 'paid'),
    (2, 'Ben', 30, 'paid'),
    (3, 'Cem', 300, 'paid'),
    (4, 'Dora', 120, 'canceled'),
    (5, 'Ben', 80, 'paid'),
    (6, 'Ada', 40, 'paid'),
    (7, 'Dora', 30, 'paid'),
    (8, 'Dora', 30, 'paid'),
    (9, 'Ben', 40, 'paid'),
    (10, 'Ada', 500, 'canceled');
-- @query
-- Columns: customer, orders, total
