SELECT series, number + 1 AS from_no, following - 1 AS to_no
FROM (
    SELECT
        series,
        number,
        LEAD(number) OVER (PARTITION BY series ORDER BY number) AS following
    FROM invoices
)
WHERE following > number + 1
ORDER BY series, from_no;
