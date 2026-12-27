-- @schema
CREATE TABLE invoices (
    id INTEGER PRIMARY KEY,
    series TEXT NOT NULL,
    number INTEGER NOT NULL,
    UNIQUE (series, number)
);
INSERT INTO invoices VALUES
    (1, 'A', 1),
    (2, 'A', 2),
    (3, 'B', 101),
    (4, 'A', 6),
    (5, 'A', 5),
    (6, 'B', 104),
    (7, 'A', 9),
    (8, 'B', 102);
-- @query
-- Columns: series, from_no, to_no
