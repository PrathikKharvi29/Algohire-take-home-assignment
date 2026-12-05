SELECT 'Q1' AS q, COALESCE((SELECT json_agg(t)::text FROM (SELECT r.id AS room_id, r.room_number, r.room_type,
       COUNT(b.id) AS confirmed_bookings,
       COALESCE(SUM(b.totalprice), 0) AS total_booked_value
FROM rooms r
LEFT JOIN bookings b ON b.room_id = r.id AND LOWER(b.status) = 'confirmed'
GROUP BY r.id, r.room_number, r.room_type
ORDER BY r.id) t), '[]') AS output
UNION ALL
SELECT 'Q2' AS q, COALESCE((SELECT json_agg(t)::text FROM (SELECT g.id AS guest_id, g.firstname, g.lastname, COUNT(b.id) AS bookings
FROM guests g
JOIN bookings b ON b.guest_id = g.id
GROUP BY g.id, g.firstname, g.lastname
HAVING COUNT(b.id) > 1
ORDER BY g.id) t), '[]') AS output
UNION ALL
SELECT 'Q3' AS q, COALESCE((SELECT json_agg(t)::text FROM (SELECT r.id AS room_id, r.room_number, r.room_type
FROM rooms r
WHERE NOT EXISTS (
  SELECT 1 FROM bookings b
  WHERE b.room_id = r.id
    AND LOWER(b.status) = 'confirmed'
    AND b.checkin  < DATE '2026-03-14'
    AND b.checkout > DATE '2026-03-12')
ORDER BY r.id) t), '[]') AS output
UNION ALL
SELECT 'Q4' AS q, COALESCE((SELECT json_agg(t)::text FROM (SELECT r.id AS room_id, r.room_number,
       COALESCE(SUM(GREATEST(LEAST(b.checkout, DATE '2026-04-01') - GREATEST(b.checkin, DATE '2026-03-01'), 0)), 0) AS march_nights
FROM rooms r
LEFT JOIN bookings b ON b.room_id = r.id AND LOWER(b.status) = 'confirmed'
GROUP BY r.id, r.room_number
ORDER BY r.id) t), '[]') AS output
UNION ALL
SELECT 'A01' AS q, COALESCE((SELECT json_agg(t)::text FROM (SELECT room_number, COUNT(*) AS rows_, STRING_AGG(id::text || ':' || room_type, ', ' ORDER BY id) AS rooms
FROM rooms GROUP BY room_number HAVING COUNT(*) > 1) t), '[]') AS output
UNION ALL
SELECT 'A02' AS q, COALESCE((SELECT json_agg(t)::text FROM (SELECT id, room_number, room_type, price_per_night FROM rooms WHERE price_per_night IS NULL OR price_per_night <= 0 ORDER BY id) t), '[]') AS output
UNION ALL
SELECT 'A03' AS q, COALESCE((SELECT json_agg(t)::text FROM (SELECT LOWER(email) AS normalized_email, COUNT(*) AS profiles, STRING_AGG(id::text, ', ' ORDER BY id) AS guest_ids
FROM guests WHERE email IS NOT NULL GROUP BY LOWER(email) HAVING COUNT(*) > 1) t), '[]') AS output
UNION ALL
SELECT 'A04' AS q, COALESCE((SELECT json_agg(t)::text FROM (SELECT id, firstname, lastname, email, phone FROM guests
WHERE email IS NULL OR email !~ '^[^@[:space:]]+@[^@[:space:]]+\.[^@[:space:]]+$' OR phone IS NULL ORDER BY id) t), '[]') AS output
UNION ALL
SELECT 'A05' AS q, COALESCE((SELECT json_agg(t)::text FROM (SELECT id, room_id, checkin, checkout, (checkout - checkin) AS nights, totalprice, status FROM bookings WHERE checkout <= checkin ORDER BY id) t), '[]') AS output
UNION ALL
SELECT 'A06' AS q, COALESCE((SELECT json_agg(t)::text FROM (SELECT a.room_id, a.id AS booking_a, a.checkin AS a_in, a.checkout AS a_out, b.id AS booking_b, b.checkin AS b_in, b.checkout AS b_out
FROM bookings a JOIN bookings b
  ON a.room_id = b.room_id AND a.id < b.id
 AND LOWER(a.status) = 'confirmed' AND LOWER(b.status) = 'confirmed'
 AND a.checkin < b.checkout AND b.checkin < a.checkout
 AND a.checkout > a.checkin AND b.checkout > b.checkin
ORDER BY a.room_id, a.id) t), '[]') AS output
UNION ALL
SELECT 'A07' AS q, COALESCE((SELECT json_agg(t)::text FROM (SELECT b.id AS booking_id, 'room' AS missing_parent, b.room_id AS missing_id FROM bookings b LEFT JOIN rooms r ON r.id = b.room_id WHERE r.id IS NULL
UNION ALL
SELECT b.id, 'guest', b.guest_id FROM bookings b LEFT JOIN guests g ON g.id = b.guest_id WHERE g.id IS NULL
ORDER BY 1) t), '[]') AS output
UNION ALL
SELECT 'A08' AS q, COALESCE((SELECT json_agg(t)::text FROM (SELECT id, status FROM bookings WHERE status NOT IN ('confirmed', 'cancelled') ORDER BY id) t), '[]') AS output
UNION ALL
SELECT 'A09' AS q, COALESCE((SELECT json_agg(t)::text FROM (SELECT b.id AS booking_id, b.room_id, (b.checkout - b.checkin) AS nights, r.price_per_night, (b.checkout - b.checkin) * r.price_per_night AS expected_total, b.totalprice AS stored_total, b.totalprice - (b.checkout - b.checkin) * r.price_per_night AS difference
FROM bookings b JOIN rooms r ON r.id = b.room_id
WHERE b.checkout > b.checkin AND b.totalprice <> (b.checkout - b.checkin) * r.price_per_night ORDER BY b.id) t), '[]') AS output
UNION ALL
SELECT 'A10' AS q, COALESCE((SELECT json_agg(t)::text FROM (SELECT booking_id, amount, paid_at, COUNT(*) AS identical_rows, STRING_AGG(id::text, ', ' ORDER BY id) AS payment_ids
FROM payments WHERE status = 'captured' GROUP BY booking_id, amount, paid_at HAVING COUNT(*) > 1) t), '[]') AS output
UNION ALL
SELECT 'A11' AS q, COALESCE((SELECT json_agg(t)::text FROM (SELECT b.id AS booking_id, b.status, b.totalprice, SUM(p.amount) AS captured_total, SUM(p.amount) - b.totalprice AS excess
FROM bookings b JOIN payments p ON p.booking_id = b.id AND p.status = 'captured'
GROUP BY b.id, b.status, b.totalprice HAVING SUM(p.amount) > b.totalprice ORDER BY b.id) t), '[]') AS output
UNION ALL
SELECT 'A12' AS q, COALESCE((SELECT json_agg(t)::text FROM (SELECT p.id AS payment_id, p.booking_id, p.amount, p.status, p.paid_at FROM payments p LEFT JOIN bookings b ON b.id = p.booking_id WHERE b.id IS NULL ORDER BY p.id) t), '[]') AS output
UNION ALL
SELECT 'A13' AS q, COALESCE((SELECT json_agg(t)::text FROM (SELECT b.id AS booking_id, b.depositpaid, COALESCE(SUM(p.amount) FILTER (WHERE p.status = 'captured'), 0) AS captured_total, COUNT(*) FILTER (WHERE p.status = 'failed') AS failed_attempts
FROM bookings b LEFT JOIN payments p ON p.booking_id = b.id
GROUP BY b.id, b.depositpaid HAVING b.depositpaid AND COALESCE(SUM(p.amount) FILTER (WHERE p.status = 'captured'), 0) = 0 ORDER BY b.id) t), '[]') AS output
UNION ALL
SELECT 'A14' AS q, COALESCE((SELECT json_agg(t)::text FROM (SELECT b.id AS booking_id, b.status, SUM(p.amount) AS captured_total, COUNT(*) FILTER (WHERE p.kind = 'refund') AS refund_rows
FROM bookings b JOIN payments p ON p.booking_id = b.id AND p.status = 'captured'
WHERE LOWER(b.status) = 'cancelled' GROUP BY b.id, b.status HAVING COUNT(*) FILTER (WHERE p.kind = 'refund') = 0) t), '[]') AS output
UNION ALL
SELECT 'A15' AS q, COALESCE((SELECT json_agg(t)::text FROM (SELECT m.id AS message_id, m.guest_id, m.subject, m.is_read, TIMESTAMP '2026-03-01 00:00' - m.created_at AS unread_for
FROM messages m LEFT JOIN guests g ON g.id = m.guest_id WHERE g.id IS NULL ORDER BY m.id) t), '[]') AS output
UNION ALL
SELECT 'A16' AS q, COALESCE((SELECT json_agg(t)::text FROM (SELECT 'booking before guest' AS problem, b.id AS row_id, b.created_at::text AS row_time, g.created_at::text AS compared_with FROM bookings b JOIN guests g ON g.id = b.guest_id WHERE b.created_at::date < g.created_at
UNION ALL
SELECT 'message before guest', m.id, m.created_at::text, g.created_at::text FROM messages m JOIN guests g ON g.id = m.guest_id WHERE m.created_at::date < g.created_at
UNION ALL
SELECT 'booking created after checkin', b.id, b.created_at::text, b.checkin::text FROM bookings b WHERE b.created_at::date > b.checkin
UNION ALL
SELECT 'payment before booking', p.id, p.paid_at::text, b.created_at::text FROM payments p JOIN bookings b ON b.id = p.booking_id WHERE p.paid_at < b.created_at
ORDER BY 1, 2) t), '[]') AS output
UNION ALL
SELECT 'A17' AS q, COALESCE((SELECT json_agg(t)::text FROM (SELECT LOWER(g.email) AS person, COUNT(b.id) AS bookings_across_profiles, STRING_AGG(b.id::text, ', ' ORDER BY b.id) AS booking_ids
FROM guests g JOIN bookings b ON b.guest_id = g.id GROUP BY LOWER(g.email) HAVING COUNT(DISTINCT g.id) > 1) t), '[]') AS output
UNION ALL
SELECT 'A18' AS q, COALESCE((SELECT json_agg(t)::text FROM (SELECT b.id AS booking_id, b.room_id, b.checkin, b.checkout, b.totalprice,
       (SELECT STRING_AGG(o.id::text, ',') FROM bookings o WHERE o.room_id = b.room_id AND o.id <> b.id AND LOWER(o.status) = 'confirmed' AND o.checkin < b.checkout AND b.checkin < o.checkout) AS overlapping_bookings,
       COUNT(p.id) AS captured_rows, STRING_AGG(p.id::text, ',' ORDER BY p.id) AS payment_ids, SUM(p.amount) AS captured_total, SUM(p.amount) - b.totalprice AS excess_charged
FROM bookings b JOIN payments p ON p.booking_id = b.id AND p.status = 'captured'
WHERE b.id = 2 GROUP BY b.id, b.room_id, b.checkin, b.checkout, b.totalprice) t), '[]') AS output
ORDER BY 1;
