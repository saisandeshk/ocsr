-- @schema
CREATE TABLE steps (
    id INTEGER PRIMARY KEY,
    parent INTEGER REFERENCES steps (id),
    step TEXT NOT NULL,
    loops INTEGER NOT NULL,
    ms REAL NOT NULL
);
INSERT INTO steps VALUES
    (1, NULL, 'Sort', 1, 480),
    (2, 1, 'Nested Loop', 1, 478),
    (3, 2, 'Hash Join', 1, 96),
    (4, 3, 'Seq Scan on orders', 1, 70),
    (5, 3, 'Hash', 1, 12),
    (6, 5, 'Seq Scan on customers', 1, 9),
    (7, 2, 'Index Scan on order_lines', 9000, 0.04);
-- @query
WITH below AS (
    SELECT parent, SUM(loops * ms) AS ms
    FROM steps
    GROUP BY parent
)
SELECT s.step, ROUND(s.loops * s.ms - COALESCE(below.ms, 0), 1) AS own_ms
FROM steps AS s
LEFT JOIN below ON below.parent = s.id
ORDER BY own_ms DESC, s.id;
