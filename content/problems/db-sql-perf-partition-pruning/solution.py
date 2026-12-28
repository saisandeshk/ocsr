SELECT s.id, COUNT(p.name) AS parts, COALESCE(SUM(p.pages), 0) AS pages
FROM searches AS s
LEFT JOIN parts AS p ON p.from_day < s.to_day AND p.to_day > s.from_day
GROUP BY s.id
ORDER BY s.id;
