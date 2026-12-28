-- @schema
CREATE TABLE projects (
    id INTEGER PRIMARY KEY,
    name TEXT NOT NULL
);
CREATE TABLE donations (
    id INTEGER PRIMARY KEY,
    project_id INTEGER NOT NULL,
    amount INTEGER NOT NULL
);
CREATE TABLE bills (
    id INTEGER PRIMARY KEY,
    project_id INTEGER NOT NULL,
    amount INTEGER NOT NULL
);
INSERT INTO projects VALUES (1, 'Playground'), (2, 'Library'), (3, 'Choir');
INSERT INTO donations VALUES (1, 1, 50), (2, 1, 50), (3, 3, 80), (4, 1, 200);
INSERT INTO bills VALUES (1, 1, 120), (2, 2, 40), (3, 1, 30);
-- @query
-- Columns: project, raised, spent
