-- @schema
CREATE TABLE tickets (
    id INTEGER PRIMARY KEY,
    guest TEXT NOT NULL,
    block TEXT NOT NULL,
    seat INTEGER NOT NULL
);
INSERT INTO tickets VALUES
    (1, 'Okafor', 'C', 1),
    (2, 'Lindt', 'A', 9),
    (3, 'Moreau', 'A', 4),
    (4, 'Sato', 'B', 4),
    (5, 'Novak', 'B', 9),
    (6, 'Perez', 'A', 1),
    (7, 'Haas', 'C', 2),
    (8, 'Rossi', 'D', 4);
-- @query
-- Columns: guest, block, seat
