WITH gifts AS (
    SELECT project_id, SUM(amount) AS raised FROM donations GROUP BY project_id
),
costs AS (
    SELECT project_id, SUM(amount) AS spent FROM bills GROUP BY project_id
)
SELECT p.name AS project, COALESCE(g.raised, 0) AS raised, COALESCE(c.spent, 0) AS spent
FROM projects p
LEFT JOIN gifts g ON g.project_id = p.id
LEFT JOIN costs c ON c.project_id = p.id
ORDER BY p.name;
