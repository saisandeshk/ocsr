SELECT
    station,
    dust,
    CASE
        WHEN dust <= 10 THEN 'good'
        WHEN dust <= 25 THEN 'fair'
        WHEN dust > 25 THEN 'poor'
        ELSE 'unknown'
    END AS level
FROM air
ORDER BY station;
