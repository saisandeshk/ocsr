-- @schema
CREATE TABLE readings (
    id INTEGER PRIMARY KEY,
    meter TEXT NOT NULL,
    day TEXT NOT NULL,
    reading INTEGER NOT NULL
);
INSERT INTO readings VALUES
    (1, 'M2', '2026-01-31', 500),
    (2, 'M1', '2026-01-31', 1200),
    (3, 'M1', '2026-03-31', 1350),
    (4, 'M1', '2026-02-28', 1290),
    (5, 'M2', '2026-03-31', 740);
-- @query
-- Columns: meter, day, reading, used
