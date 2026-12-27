SELECT city, COUNT(*) AS rides, COUNT(stars) AS rated, ROUND(AVG(stars), 2) AS stars
FROM rides
GROUP BY city
ORDER BY city;
