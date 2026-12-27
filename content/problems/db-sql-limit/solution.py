SELECT id, title, votes
FROM ideas
ORDER BY votes DESC, id DESC
LIMIT 3 OFFSET 3;
