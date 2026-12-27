SELECT
    station,
    MIN(NULLIF(celsius, -999)) AS coldest,
    MAX(NULLIF(celsius, -999)) AS warmest,
    MAX(NULLIF(celsius, -999)) - MIN(NULLIF(celsius, -999)) AS swing
FROM readings
GROUP BY station
ORDER BY station;
