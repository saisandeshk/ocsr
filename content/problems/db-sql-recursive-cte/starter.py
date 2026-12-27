-- @schema
CREATE TABLE parts (
    whole TEXT NOT NULL,
    part TEXT NOT NULL,
    pieces INTEGER NOT NULL,
    PRIMARY KEY (whole, part)
);
INSERT INTO parts VALUES
    ('Bicycle', 'Wheel', 2),
    ('Bicycle', 'Frame', 1),
    ('Wheel', 'Spoke', 32),
    ('Wheel', 'Hub', 1),
    ('Hub', 'Bolt', 2),
    ('Frame', 'Bolt', 4),
    ('Trailer', 'Wheel', 2),
    ('Trailer', 'Box', 1);
-- @query
-- Columns: part, pieces
