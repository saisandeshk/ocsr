-- @schema
CREATE TABLE moves (
    id INTEGER PRIMARY KEY,
    parcel TEXT NOT NULL,
    place TEXT NOT NULL,
    at TEXT NOT NULL
);
INSERT INTO moves VALUES
    (1, 'A7', 'Paris', '2026-03-01 08:00'),
    (2, 'B2', 'Oslo', '2026-03-01 09:00'),
    (3, 'C5', 'Rome', '2026-03-01 09:30'),
    (4, 'A7', 'Lyon', '2026-03-02 18:00'),
    (5, 'C5', 'Van 12', '2026-03-03 11:30'),
    (6, 'C5', 'Customer', '2026-03-03 11:30'),
    (7, 'A7', 'Dijon', '2026-03-02 12:00');
-- @query
-- Columns: parcel, place, at
