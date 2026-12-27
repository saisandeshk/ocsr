SELECT id AS parcel, weight
FROM parcels
WHERE CAST(weight AS REAL) >= 10
ORDER BY id;
