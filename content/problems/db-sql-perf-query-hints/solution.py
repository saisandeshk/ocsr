ANALYZE;

SELECT id, subject
FROM tickets
WHERE email = 'ana@example.com' AND done = 0
ORDER BY id;
