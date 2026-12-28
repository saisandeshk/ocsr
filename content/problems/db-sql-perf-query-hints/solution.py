-- @schema
CREATE TABLE tickets (
    id INTEGER PRIMARY KEY,
    email TEXT NOT NULL,
    subject TEXT NOT NULL,
    done INTEGER NOT NULL
);
INSERT INTO tickets VALUES
    (1, 'ana@example.com', 'Cannot log in', 1),
    (2, 'ben@example.com', 'Wrong invoice', 0),
    (3, 'cleo@example.com', 'Printer offline', 0),
    (4, 'dan@example.com', 'New address', 0),
    (5, 'ben@example.com', 'Parcel is late', 1),
    (6, 'ana@example.com', 'Page is empty', 0),
    (7, 'eli@example.com', 'Forgot password', 0),
    (8, 'fay@example.com', 'Refund', 0),
    (9, 'cleo@example.com', 'Paper is stuck', 0),
    (10, 'gil@example.com', 'Change of name', 0),
    (11, 'eli@example.com', 'Two accounts', 1),
    (12, 'fay@example.com', 'Refund, again', 0);
CREATE INDEX tickets_by_done ON tickets (done);
CREATE INDEX tickets_by_email ON tickets (email);
-- @query
ANALYZE;

SELECT id, subject
FROM tickets
WHERE email = 'ana@example.com' AND done = 0
ORDER BY id;
