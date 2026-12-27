SELECT
    meter,
    day,
    reading,
    reading - LAG(reading) OVER (PARTITION BY meter ORDER BY day) AS used
FROM readings
ORDER BY meter, day;
