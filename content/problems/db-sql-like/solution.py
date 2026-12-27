SELECT name, megabytes
FROM catalog
WHERE name LIKE 'tmp\_%' ESCAPE '\'
ORDER BY megabytes DESC;
