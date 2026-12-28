SELECT person FROM speaks WHERE language = 'French'
INTERSECT
SELECT person FROM speaks WHERE language = 'Arabic'
ORDER BY person;
