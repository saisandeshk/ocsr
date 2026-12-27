-- @schema
CREATE TABLE visits (
    id INTEGER PRIMARY KEY,
    day TEXT NOT NULL,
    card TEXT NOT NULL
);
INSERT INTO visits VALUES
    (1, '2026-07-01', 'A'),
    (2, '2026-07-01', 'B'),
    (3, '2026-07-01', 'A'),
    (4, '2026-07-02', 'C'),
    (5, '2026-07-02', 'A'),
    (6, '2026-07-03', 'B'),
    (7, '2026-07-03', 'D'),
    (8, '2026-07-03', 'C'),
    (9, '2026-07-03', 'B');
-- @query
-- Columns: day, visits, visitors
