-- @schema
CREATE TABLE readings (
    id INTEGER PRIMARY KEY,
    station TEXT NOT NULL,
    celsius REAL NOT NULL
);
INSERT INTO readings VALUES
    (1, 'North', -3.5),
    (2, 'Coast', 9.0),
    (3, 'Hill', -999),
    (4, 'North', -999),
    (5, 'Coast', 11.5),
    (6, 'North', 4.0),
    (7, 'Hill', -999),
    (8, 'Coast', 6.0);
-- @query
-- Columns: station, coldest, warmest, swing
