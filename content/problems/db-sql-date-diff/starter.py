-- @schema
CREATE TABLE loans (
    id INTEGER PRIMARY KEY,
    title TEXT NOT NULL,
    due TEXT NOT NULL,
    returned TEXT
);
INSERT INTO loans VALUES
    (1, 'Emma', '2026-02-26', '2026-03-02'),
    (2, 'Dune', '2026-03-08', '2026-03-08'),
    (3, 'Momo', '2026-02-10', NULL),
    (4, 'Ulysses', '2026-03-20', NULL),
    (5, 'Faust', '2025-12-30', '2026-01-02'),
    (6, 'Walden', '2024-02-26', '2024-03-02');
-- @query
-- Columns: title, days
