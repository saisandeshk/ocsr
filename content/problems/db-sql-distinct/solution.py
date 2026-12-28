SELECT DISTINCT MIN(white, black) AS player, MAX(white, black) AS opponent
FROM games
ORDER BY player, opponent;
