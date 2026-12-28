SELECT box, MIN(rent) AS lowest, MAX(rent) AS highest, COUNT(*) AS flats
FROM (SELECT rent, NTILE(4) OVER (ORDER BY rent) AS box FROM flats)
GROUP BY box
ORDER BY box;
