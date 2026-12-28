SELECT
    item,
    SUM(CASE WHEN kind = 'in' THEN pieces ELSE 0 END) AS came,
    SUM(CASE WHEN kind = 'out' THEN pieces ELSE 0 END) AS went,
    SUM(CASE WHEN kind = 'in' THEN pieces ELSE -pieces END) AS stock
FROM moves
GROUP BY item
ORDER BY item;
