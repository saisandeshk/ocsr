-- @schema
CREATE TABLE parts (
    name TEXT PRIMARY KEY,
    from_day TEXT NOT NULL,
    to_day TEXT NOT NULL,
    pages INTEGER NOT NULL
);
CREATE TABLE searches (
    id INTEGER PRIMARY KEY,
    from_day TEXT NOT NULL,
    to_day TEXT NOT NULL
);
INSERT INTO parts VALUES
    ('orders_2026_01', '2026-01-01', '2026-02-01', 120),
    ('orders_2026_02', '2026-02-01', '2026-03-01', 110),
    ('orders_2026_03', '2026-03-01', '2026-04-01', 140),
    ('orders_2026_04', '2026-04-01', '2026-05-01', 130),
    ('orders_2026_05', '2026-05-01', '2026-06-01', 90);
INSERT INTO searches VALUES
    (1, '2026-03-01', '2026-04-01'),
    (2, '2026-01-20', '2026-02-10'),
    (3, '2026-03-15', '2026-03-16'),
    (4, '2026-01-01', '2027-01-01'),
    (5, '2025-06-01', '2025-07-01');
-- @query
SELECT s.id, COUNT(p.name) AS parts, COALESCE(SUM(p.pages), 0) AS pages
FROM searches AS s
LEFT JOIN parts AS p ON p.from_day < s.to_day AND p.to_day > s.from_day
GROUP BY s.id
ORDER BY s.id;
