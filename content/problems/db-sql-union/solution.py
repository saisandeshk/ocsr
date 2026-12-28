-- @schema
CREATE TABLE cash (
    id INTEGER PRIMARY KEY,
    day TEXT NOT NULL,
    cents INTEGER NOT NULL
);
CREATE TABLE cards (
    id INTEGER PRIMARY KEY,
    day TEXT NOT NULL,
    cents INTEGER NOT NULL
);
INSERT INTO cash VALUES
    (1, '2026-03-02', 250),
    (2, '2026-03-02', 480),
    (3, '2026-03-02', 250),
    (4, '2026-03-03', 320),
    (5, '2026-03-04', 700);
INSERT INTO cards VALUES
    (1, '2026-03-02', 480),
    (2, '2026-03-02', 1250),
    (3, '2026-03-03', 990),
    (4, '2026-03-03', 320),
    (5, '2026-03-05', 640);
-- @query
SELECT day, COUNT(*) AS payments, SUM(cents) AS cents
FROM (
    SELECT day, cents FROM cash
    UNION ALL
    SELECT day, cents FROM cards
)
GROUP BY day
ORDER BY day;
