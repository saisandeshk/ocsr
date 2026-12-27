SELECT name, answer
FROM guests
WHERE answer <> 'yes' OR answer IS NULL
ORDER BY id;
