SELECT r.name AS room, b.guest
FROM rooms r
LEFT JOIN bookings b ON b.room_id = r.id AND b.night = '2026-05-04'
ORDER BY r.name;
