SELECT
    title,
    CAST(
        julianday(COALESCE(returned, '2026-03-10')) - julianday(due) AS INTEGER
    ) AS days
FROM loans
WHERE COALESCE(returned, '2026-03-10') > due
ORDER BY days DESC, title;
