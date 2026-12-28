-- @schema
CREATE TABLE games (
    id INTEGER PRIMARY KEY,
    white TEXT NOT NULL,
    black TEXT NOT NULL
);
INSERT INTO games VALUES
    (1, 'Ben', 'Ada'),
    (2, 'Ada', 'Ben'),
    (3, 'Cem', 'Ada'),
    (4, 'Ben', 'Ada'),
    (5, 'Dora', 'Cem');
-- @query
-- Columns: player, opponent
