-- @schema
CREATE TABLE flats (
    id INTEGER PRIMARY KEY,
    street TEXT NOT NULL,
    rent INTEGER NOT NULL
);
INSERT INTO flats VALUES
    (1, 'Mill Lane', 640),
    (2, 'Castle Hill', 4200),
    (3, 'Station Road', 520),
    (4, 'Mill Lane', 590),
    (5, 'Park Street', 950),
    (6, 'Harbor Walk', 780),
    (7, 'Station Road', 480),
    (8, 'Park Street', 700),
    (9, 'Mill Lane', 610),
    (10, 'Station Road', 560);
-- @query
SELECT box, MIN(rent) AS lowest, MAX(rent) AS highest, COUNT(*) AS flats
FROM (SELECT rent, NTILE(4) OVER (ORDER BY rent) AS box FROM flats)
GROUP BY box
ORDER BY box;
