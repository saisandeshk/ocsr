-- @schema
CREATE TABLE trains (
    id INTEGER PRIMARY KEY,
    time TEXT NOT NULL,
    destination TEXT NOT NULL,
    seats INTEGER NOT NULL
);
INSERT INTO trains VALUES
    (1, '11:20', 'Bergen', 12),
    (2, '07:30', 'Bergen', 0),
    (3, '09:15', 'Voss', 4),
    (4, '10:00', 'Oslo', 40),
    (5, '13:45', 'Voss', 0),
    (6, '16:05', 'Bergen', 1);
-- @query
-- Columns: time, destination, seats
