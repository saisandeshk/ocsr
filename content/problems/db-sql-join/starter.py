-- @schema
CREATE TABLE zones (
    id INTEGER PRIMARY KEY,
    name TEXT NOT NULL
);
CREATE TABLE rides (
    id INTEGER PRIMARY KEY,
    zone_id INTEGER,
    fare REAL NOT NULL
);
INSERT INTO zones VALUES (1, 'Harbor'), (2, 'Old town'), (3, 'Airport'), (4, 'Stadium');
INSERT INTO rides VALUES
    (1, 3, 52.0),
    (2, 1, 9.5),
    (3, 9, 14.0),
    (4, 3, 48.0),
    (5, NULL, 11.0),
    (6, 2, 7.0);
-- @query
-- Columns: ride, zone, fare
