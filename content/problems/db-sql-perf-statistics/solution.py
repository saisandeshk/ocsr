SELECT name, different, ROUND(1.0 * filled / different, 1) AS per_value
FROM (
    SELECT 'bike' AS name, COUNT(bike) AS filled, COUNT(DISTINCT bike) AS different
    FROM rides
    UNION ALL
    SELECT 'station', COUNT(station), COUNT(DISTINCT station)
    FROM rides
    UNION ALL
    SELECT 'coupon', COUNT(coupon), COUNT(DISTINCT coupon)
    FROM rides
)
ORDER BY per_value, name;
