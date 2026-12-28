-- @schema
CREATE TABLE rides (
    id INTEGER PRIMARY KEY,
    bike INTEGER NOT NULL,
    station TEXT NOT NULL,
    coupon TEXT
);
INSERT INTO rides VALUES
    (1, 7, 'Harbor', NULL),
    (2, 3, 'Harbor', 'SPRING'),
    (3, 9, 'Museum', NULL),
    (4, 7, 'Harbor', NULL),
    (5, 4, 'Harbor', NULL),
    (6, 3, 'Station', NULL),
    (7, 8, 'Harbor', 'SPRING'),
    (8, 7, 'Harbor', NULL),
    (9, 9, 'Museum', NULL),
    (10, 4, 'Harbor', 'FRIEND'),
    (11, 3, 'Museum', NULL),
    (12, 7, 'Harbor', NULL);
-- @query
SELECT name, different, ROUND(1.0 * filled / different, 1) AS per_value
FROM (
    SELECT 'bike' AS name, COUNT(bike) AS filled, COUNT(DISTINCT bike) AS different FROM rides
    UNION ALL
    SELECT 'station', COUNT(station), COUNT(DISTINCT station) FROM rides
    UNION ALL
    SELECT 'coupon', COUNT(coupon), COUNT(DISTINCT coupon) FROM rides
)
ORDER BY per_value, name;
