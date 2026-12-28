-- @schema
CREATE TABLE guests (
    id INTEGER PRIMARY KEY,
    name TEXT NOT NULL,
    answer TEXT
);
INSERT INTO guests VALUES
    (1, 'Mara', 'yes'),
    (2, 'Jonas', NULL),
    (3, 'Priya', 'no'),
    (4, 'Tom', 'yes'),
    (5, 'Lena', NULL),
    (6, 'Omar', 'maybe');
-- @query
-- Columns: name, answer
