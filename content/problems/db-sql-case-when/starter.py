-- @schema
CREATE TABLE air (
    station TEXT PRIMARY KEY,
    dust REAL
);
INSERT INTO air VALUES
    ('Tunnel', 61.5),
    ('Park', 8),
    ('School', NULL),
    ('Harbor', 25),
    ('Bridge', 25.5),
    ('Hill', 10);
-- @query
-- Columns: station, dust, level
