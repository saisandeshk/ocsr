SELECT s.name AS shelter, COUNT(a.id) AS animals
FROM shelters s
LEFT JOIN animals a ON a.shelter_id = s.id
GROUP BY s.id, s.name
ORDER BY COUNT(a.id), s.name;
