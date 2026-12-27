-- @schema
CREATE TABLE players (
    id INTEGER PRIMARY KEY,
    name TEXT NOT NULL,
    team TEXT NOT NULL
);
INSERT INTO players VALUES
    (1, 'Kim', 'Foxes'),
    (2, 'Ole', 'Foxes'),
    (3, 'Ada', 'Owls'),
    (4, 'Kim', 'Bears'),
    (5, 'Lea', 'Bears'),
    (6, 'Tim', 'Owls'),
    (7, 'Max', 'Foxes');
-- @query
-- Columns: team, player
