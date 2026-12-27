SELECT street || COALESCE(', ' || extra, '') || ', ' || city AS label
FROM addresses
ORDER BY id;
