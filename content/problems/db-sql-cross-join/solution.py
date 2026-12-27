SELECT d.day, s.name AS shift
FROM days d
CROSS JOIN shifts s
WHERE NOT EXISTS (SELECT 1 FROM plan p WHERE p.day = d.day AND p.shift = s.name)
ORDER BY d.day, s.name;
