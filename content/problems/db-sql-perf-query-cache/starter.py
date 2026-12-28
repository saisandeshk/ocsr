-- @schema
CREATE TABLE cache (
    product_id INTEGER PRIMARY KEY,
    price INTEGER NOT NULL,
    version INTEGER NOT NULL
);
CREATE TABLE messages (
    id INTEGER PRIMARY KEY,
    product_id INTEGER NOT NULL,
    price INTEGER NOT NULL,
    version INTEGER NOT NULL
);
INSERT INTO cache VALUES
    (1, 1990, 3),
    (2, 500, 1),
    (4, 75, 8);
INSERT INTO messages VALUES
    (1, 2, 650, 4),
    (2, 2, 600, 3),
    (3, 3, 1200, 1),
    (4, 1, 1790, 2),
    (5, 3, 1150, 2),
    (6, 3, 1200, 1);
-- @query
-- Columns: product_id, price, version
