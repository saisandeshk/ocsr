-- @schema
CREATE TABLE lots (
    id INTEGER PRIMARY KEY,
    name TEXT NOT NULL
);
CREATE TABLE bids (
    id INTEGER PRIMARY KEY,
    lot_id INTEGER NOT NULL,
    amount INTEGER NOT NULL
);
INSERT INTO lots VALUES (1, 'Clock'), (2, 'Vase'), (3, 'Map'), (4, 'Stool');
INSERT INTO bids VALUES
    (1, 1, 40),
    (2, 2, 60),
    (3, 1, 90),
    (4, 3, 35),
    (5, 2, 20),
    (6, 1, 75),
    (7, 2, 60);
-- @query
-- Columns: lot, price
