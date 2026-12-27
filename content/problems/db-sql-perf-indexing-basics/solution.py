-- @schema
CREATE TABLE messages (
    id INTEGER PRIMARY KEY,
    room TEXT NOT NULL,
    sent TEXT NOT NULL,
    author TEXT NOT NULL,
    text TEXT NOT NULL
);
INSERT INTO messages VALUES
    (1, 'garden', '2026-03-01 08:00', 'Ana', 'Who has a spade?'),
    (2, 'music', '2026-03-01 09:30', 'Ben', 'Concert on Friday'),
    (3, 'garden', '2026-03-01 10:15', 'Cleo', 'I have two'),
    (4, 'travel', '2026-03-01 12:00', 'Dan', 'All trains are late'),
    (5, 'garden', '2026-03-02 07:45', 'Ana', 'Thank you'),
    (6, 'music', '2026-03-02 11:00', 'Eli', 'Who sings?'),
    (7, 'garden', '2026-03-02 18:20', 'Ben', 'Rain tomorrow'),
    (8, 'music', '2026-03-03 09:10', 'Fay', 'I do'),
    (9, 'travel', '2026-03-03 16:00', 'Cleo', 'Back on time');
-- @query
CREATE INDEX messages_by_room ON messages (room, sent);

SELECT sent, author, text
FROM messages
WHERE room = 'garden'
ORDER BY sent DESC
LIMIT 3;
