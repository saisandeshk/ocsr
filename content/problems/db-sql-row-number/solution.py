SELECT parcel, place, at
FROM (
    SELECT *, ROW_NUMBER() OVER (PARTITION BY parcel ORDER BY at DESC, id DESC) AS n
    FROM moves
)
WHERE n = 1
ORDER BY parcel;
