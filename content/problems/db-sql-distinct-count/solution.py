SELECT day, COUNT(*) AS visits, COUNT(DISTINCT card) AS visitors
FROM visits
GROUP BY day
UNION ALL
SELECT 'all', COUNT(*), COUNT(DISTINCT card)
FROM visits
ORDER BY day;
