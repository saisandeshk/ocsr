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
WITH costs AS (
    SELECT id, pages + 0.01 * total AS scan, 4 * (3 + found) + 0.01 * found AS by_index
    FROM searches
)
SELECT id,
       ROUND(scan, 2) AS scan_cost,
       ROUND(by_index, 2) AS index_cost,
       CASE WHEN by_index < scan THEN 'index' ELSE 'scan' END AS plan
FROM costs
ORDER BY id;
