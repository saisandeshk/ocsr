-- @schema
CREATE TABLE rides (
    id INTEGER PRIMARY KEY,
    city TEXT NOT NULL,
    stars INTEGER
);
INSERT INTO rides VALUES
    (1, 'Oslo', NULL),
    (2, 'Lima', 5),
    (3, 'Oslo', 5),
    (4, 'Lima', 4),
    (5, 'Quito', NULL),
    (6, 'Oslo', NULL),
    (7, 'Lima', 5),
    (8, 'Oslo', NULL);
-- @query
-- Columns: city, rides, rated, stars
