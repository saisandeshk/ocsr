SELECT team, name AS player
FROM players
WHERE team IN (SELECT team FROM players WHERE name = 'Kim')
ORDER BY team, name;
