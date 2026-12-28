SELECT a.room, a.id AS meeting, b.id AS other
FROM meetings a
JOIN meetings b ON a.room = b.room AND a.id < b.id
WHERE a.begins < b.ends AND b.begins < a.ends
ORDER BY a.id, b.id;
