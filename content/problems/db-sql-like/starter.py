-- @schema
CREATE TABLE catalog (
    id INTEGER PRIMARY KEY,
    name TEXT NOT NULL,
    megabytes INTEGER NOT NULL
);
INSERT INTO catalog VALUES
    (1, 'orders', 8000),
    (2, 'tmp_import', 120),
    (3, 'TMP_users', 45),
    (4, 'tmpl_invoice', 12),
    (5, 'old_tmp_orders', 300),
    (6, 'tmp_2025_03', 900),
    (7, 'temperature', 5000);
-- @query
-- Columns: name, megabytes
