-- @schema
CREATE TABLE days (day TEXT PRIMARY KEY);
CREATE TABLE shifts (name TEXT PRIMARY KEY);
CREATE TABLE plan (
    id INTEGER PRIMARY KEY,
    day TEXT NOT NULL,
    shift TEXT NOT NULL,
    person TEXT NOT NULL
);
INSERT INTO days VALUES ('2026-06-01'), ('2026-06-02'), ('2026-06-03');
INSERT INTO shifts VALUES ('early'), ('late'), ('night');
INSERT INTO plan VALUES
    (1, '2026-06-01', 'early', 'Ana'),
    (2, '2026-06-01', 'late', 'Bo'),
    (3, '2026-06-02', 'late', 'Ana'),
    (4, '2026-06-02', 'late', 'Cy'),
    (5, '2026-06-01', 'night', 'Cy'),
    (6, '2026-06-03', 'early', 'Bo'),
    (7, '2026-06-02', 'night', 'Dee');
-- @query
-- Columns: day, shift
