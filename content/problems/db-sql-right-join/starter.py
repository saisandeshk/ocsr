-- @schema
CREATE TABLE own (
    ref TEXT PRIMARY KEY,
    cents INTEGER NOT NULL
);
CREATE TABLE bank (
    ref TEXT PRIMARY KEY,
    cents INTEGER NOT NULL
);
INSERT INTO own VALUES ('R1', 5000), ('R2', 1200), ('R3', 800), ('R5', 300);
INSERT INTO bank VALUES ('R1', 5000), ('R2', 2100), ('R4', 650), ('R5', 300);
-- @query
-- Columns: ref, own_cents, bank_cents
