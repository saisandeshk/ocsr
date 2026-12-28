WITH below AS (
    SELECT parent, SUM(loops * ms) AS ms
    FROM steps
    GROUP BY parent
)
SELECT s.step, ROUND(s.loops * s.ms - COALESCE(below.ms, 0), 1) AS own_ms
FROM steps AS s
LEFT JOIN below ON below.parent = s.id
ORDER BY own_ms DESC, s.id;
