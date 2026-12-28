-- @schema
CREATE TABLE flats (
    id INTEGER PRIMARY KEY,
    district TEXT NOT NULL,
    rent INTEGER NOT NULL
);
INSERT INTO flats VALUES
    (1, 'Harbor', 900),
    (2, 'Hill', 500),
    (3, 'Harbor', 1300),
    (4, 'Hill', 700),
    (5, 'Station', 650),
    (6, 'Harbor', 1400);
-- @query
-- Columns: id, district, rent
