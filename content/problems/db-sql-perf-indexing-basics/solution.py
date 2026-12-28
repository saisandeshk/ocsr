CREATE INDEX messages_by_room ON messages (room, sent);

SELECT sent, author, text
FROM messages
WHERE room = 'garden'
ORDER BY sent DESC
LIMIT 3;
