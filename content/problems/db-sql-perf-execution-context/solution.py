SELECT t.name AS tbl, f."from" AS col
FROM sqlite_schema AS t
JOIN pragma_foreign_key_list(t.name) AS f
WHERE t.type = 'table'
  AND NOT EXISTS (
    SELECT 1
    FROM pragma_index_list(t.name) AS i
    JOIN pragma_index_info(i.name) AS c
    WHERE c.seqno = 0 AND c.name = f."from"
  )
ORDER BY tbl, col;
