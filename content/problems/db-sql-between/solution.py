SELECT id, paid_at, cents
FROM payments
WHERE paid_at >= '2026-03-01' AND paid_at < '2026-04-01'
ORDER BY paid_at;
