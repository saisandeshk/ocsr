WITH costs AS (
    SELECT id, pages + 0.01 * total AS scan, 4 * (3 + found) + 0.01 * found AS by_index
    FROM searches
)
SELECT id,
       ROUND(scan, 2) AS scan_cost,
       ROUND(by_index, 2) AS index_cost,
       CASE WHEN by_index < scan THEN 'index' ELSE 'scan' END AS plan
FROM costs
ORDER BY id;
