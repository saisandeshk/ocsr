SELECT
    dish,
    SUM(votes) AS votes,
    ROUND(1.0 * SUM(stars * votes) / SUM(votes), 2) AS stars
FROM ratings
GROUP BY dish
ORDER BY dish;
