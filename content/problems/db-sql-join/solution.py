SELECT r.id AS ride, z.name AS zone, r.fare
FROM rides r
JOIN zones z ON r.zone_id = z.id
ORDER BY r.id;
