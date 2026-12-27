-- @schema
CREATE TABLE rooms (
    id INTEGER PRIMARY KEY,
    name TEXT NOT NULL
);
CREATE TABLE bookings (
    id INTEGER PRIMARY KEY,
    room_id INTEGER NOT NULL,
    night TEXT NOT NULL,
    guest TEXT NOT NULL
);
INSERT INTO rooms VALUES (1, 'Blue'), (2, 'Garden'), (3, 'Attic'), (4, 'Tower');
INSERT INTO bookings VALUES
    (1, 1, '2026-05-03', 'Kim'),
    (2, 2, '2026-05-03', 'Berg'),
    (3, 4, '2026-05-04', 'Haas'),
    (4, 1, '2026-05-04', 'Lopez'),
    (5, 4, '2026-05-05', 'Haas');
-- @query
-- Columns: room, guest
