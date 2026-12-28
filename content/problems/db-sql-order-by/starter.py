-- @schema
CREATE TABLE tasks (
    id INTEGER PRIMARY KEY,
    title TEXT NOT NULL,
    due TEXT,
    priority INTEGER NOT NULL
);
INSERT INTO tasks VALUES
    (1, 'Send the invoice', '2026-04-03', 2),
    (2, 'Tidy the archive', NULL, 1),
    (3, 'Renew the domain', '2026-04-01', 3),
    (4, 'Call the landlord', '2026-04-03', 3),
    (5, 'Learn Norwegian', NULL, 2),
    (6, 'Return the books', '2026-04-03', 2);
-- @query
-- Columns: title, due, priority
