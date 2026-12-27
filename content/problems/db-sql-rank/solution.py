SELECT event, place, athlete, seconds
FROM (
    SELECT *, RANK() OVER (PARTITION BY event ORDER BY seconds) AS place
    FROM results
)
WHERE place <= 3
ORDER BY event, place, athlete;
