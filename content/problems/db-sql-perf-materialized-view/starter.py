-- @schema
CREATE TABLE sales (
    id INTEGER PRIMARY KEY,
    shop TEXT NOT NULL,
    cents INTEGER NOT NULL
);
INSERT INTO sales VALUES
    (1, 'Harbor', 1200),
    (2, 'Center', 800),
    (3, 'Harbor', 300),
    (4, 'Center', 950),
    (5, 'Harbor', 500);
-- @query
-- Columns: shop, sales, cents
