SELECT day, COUNT(*) AS payments, SUM(cents) AS cents
FROM (
    SELECT day, cents FROM cash
    UNION ALL
    SELECT day, cents FROM cards
)
GROUP BY day
ORDER BY day;
