-- @schema
CREATE TABLE parcels (
    id INTEGER PRIMARY KEY,
    weight TEXT NOT NULL
);
INSERT INTO parcels VALUES
    (1, '9'),
    (2, '12.5'),
    (3, '10'),
    (4, '7.5'),
    (5, '100'),
    (6, '0.8');
-- @query
-- Columns: parcel, weight
