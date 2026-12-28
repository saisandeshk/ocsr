SELECT COALESCE(o.ref, b.ref) AS ref, o.cents AS own_cents, b.cents AS bank_cents
FROM own o
FULL JOIN bank b ON b.ref = o.ref
WHERE o.cents IS DISTINCT FROM b.cents
ORDER BY COALESCE(o.ref, b.ref);
