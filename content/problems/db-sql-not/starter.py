-- @schema
CREATE TABLE plants (
    id INTEGER PRIMARY KEY,
    name TEXT NOT NULL
);
CREATE TABLE waterings (
    id INTEGER PRIMARY KEY,
    plant_id INTEGER,
    day TEXT NOT NULL
);
INSERT INTO plants VALUES
    (1, 'Fern'), (2, 'Palm'), (3, 'Ivy'), (4, 'Cactus'), (5, 'Orchid');
INSERT INTO waterings VALUES
    (1, 3, '2026-05-04'),
    (2, 1, '2026-05-04'),
    (3, NULL, '2026-05-05'),
    (4, 3, '2026-05-06'),
    (5, 5, '2026-05-07');
-- @query
-- Columns: plant
