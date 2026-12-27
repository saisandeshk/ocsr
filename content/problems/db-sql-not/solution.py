SELECT name AS plant
FROM plants p
WHERE NOT EXISTS (SELECT 1 FROM waterings w WHERE w.plant_id = p.id)
ORDER BY name;
