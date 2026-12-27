-- @schema
CREATE TABLE moves (
    id INTEGER PRIMARY KEY,
    item TEXT NOT NULL,
    kind TEXT NOT NULL,
    pieces INTEGER NOT NULL
);
INSERT INTO moves VALUES
    (1, 'Flour', 'in', 40),
    (2, 'Sugar', 'in', 30),
    (3, 'Flour', 'out', 15),
    (4, 'Salt', 'in', 25),
    (5, 'Sugar', 'out', 10),
    (6, 'Flour', 'in', 20),
    (7, 'Sugar', 'out', 20);
-- @query
-- Columns: item, came, went, stock
