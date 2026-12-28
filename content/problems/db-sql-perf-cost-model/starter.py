-- @schema
CREATE TABLE searches (
    id INTEGER PRIMARY KEY,
    question TEXT NOT NULL,
    pages INTEGER NOT NULL,
    total INTEGER NOT NULL,
    found INTEGER NOT NULL
);
INSERT INTO searches VALUES
    (1, 'one order by its number', 10000, 1000000, 1),
    (2, 'the orders of one customer', 10000, 1000000, 20),
    (3, 'the orders of one day', 10000, 1000000, 2700),
    (4, 'the orders of one product', 10000, 1000000, 5000),
    (5, 'one city by its name', 1, 90, 1),
    (6, 'one hour in a log', 200000, 10000000, 40000);
-- @query
-- Columns: id, scan_cost, index_cost, plan
