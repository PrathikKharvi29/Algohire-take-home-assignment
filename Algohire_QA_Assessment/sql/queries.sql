-- Algohire QA assessment, Part 5. PostgreSQL. Synthetic data from the assessment PDF only (not a real product DB).
-- "Now" for every date calculation is 2026-03-01 00:00. Conventions: a checkout day frees the room that day
-- (half-open stay [checkin, checkout)); status is compared case-insensitively because booking 8 uses 'Confirmed'.
-- Each query starts with a "-- <ID>:" line holding its one-line explanation and ends with a semicolon.

-- ===================== SETUP (schema + seed exactly as supplied) =====================
CREATE TABLE rooms (id INT PRIMARY KEY, room_number TEXT, room_type TEXT, beds INT, price_per_night INT, accessible BOOLEAN);
CREATE TABLE guests (id INT PRIMARY KEY, firstname TEXT, lastname TEXT, email TEXT, phone TEXT, created_at DATE);
CREATE TABLE bookings (id INT PRIMARY KEY, room_id INT, guest_id INT, checkin DATE, checkout DATE, totalprice INT, depositpaid BOOLEAN, status TEXT, created_at TIMESTAMP);
CREATE TABLE payments (id INT PRIMARY KEY, booking_id INT, amount INT, kind TEXT, status TEXT, paid_at TIMESTAMP);
CREATE TABLE messages (id INT PRIMARY KEY, guest_id INT, subject TEXT, created_at TIMESTAMP, is_read BOOLEAN);

INSERT INTO rooms VALUES
(1,'101','Single',1,2500,FALSE),
(2,'102','Double',2,4000,TRUE),
(3,'103','Twin',2,3800,FALSE),
(4,'201','Family',4,6500,TRUE),
(5,'202','Suite',2,NULL,FALSE),
(6,'101','Double',2,4000,FALSE),
(7,'203','Single',1,0,FALSE);
INSERT INTO guests VALUES
(1,'Rahul','Verma','rahul.verma@example.com','9800000001','2026-01-04'),
(2,'Meera','Nair','meera.nair@example.com','9800000002','2026-01-09'),
(3,'Arjun','Mehta','arjun.mehta@example.com',NULL,'2026-01-15'),
(4,'Rahul','Verma','Rahul.Verma@example.com','9800000001','2026-01-20'),
(5,'Fatima','Khan','fatima.khanexample.com','9800000005','2026-02-01'),
(6,'Daniel','Joseph','daniel.joseph@example.com','9800000006','2026-02-11'),
(7,'Priya','Iyer','priya.iyer@example.com','9800000007','2026-02-14'),
(8,'Sameer','Ali','sameer.ali@example.com','9800000008','2026-02-25');
INSERT INTO bookings VALUES
(1,1,1,'2026-03-10','2026-03-14',10000,TRUE,'confirmed','2026-02-01 10:00'),
(2,1,2,'2026-03-12','2026-03-15',7500,TRUE,'confirmed','2026-02-03 11:30'),
(3,2,3,'2026-03-05','2026-03-03',8000,FALSE,'confirmed','2026-02-04 09:15'),
(4,3,4,'2026-03-20','2026-03-20',3800,FALSE,'confirmed','2026-02-06 16:00'),
(5,4,6,'2026-02-10','2026-02-13',19500,TRUE,'confirmed','2026-02-20 12:00'),
(6,9,7,'2026-03-08','2026-03-09',2500,TRUE,'confirmed','2026-02-15 08:45'),
(7,2,42,'2026-03-18','2026-03-21',12000,TRUE,'confirmed','2026-02-16 14:20'),
(8,4,2,'2026-03-25','2026-03-28',21000,TRUE,'Confirmed','2026-02-18 19:05'),
(9,3,8,'2026-03-12','2026-03-14',7600,TRUE,'cancelled','2026-02-22 07:40'),
(10,2,1,'2026-04-02','2026-04-04',8000,FALSE,'confirmed','2026-02-26 21:10'),
(11,6,6,'2026-03-12','2026-03-13',4000,TRUE,'confirmed','2026-02-27 10:00');
INSERT INTO payments VALUES
(1,1,10000,'charge','captured','2026-02-01 10:02'),
(2,2,7500,'charge','captured','2026-02-03 11:31'),
(3,2,7500,'charge','captured','2026-02-03 11:31'),
(4,5,19500,'charge','captured','2026-02-20 12:01'),
(5,8,25000,'charge','captured','2026-02-18 19:06'),
(6,9,7600,'charge','captured','2026-02-22 07:41'),
(7,15,4000,'charge','captured','2026-02-24 13:00'),
(8,11,4000,'charge','failed','2026-02-27 10:01'),
(9,6,2500,'charge','captured','2026-02-15 08:40');
INSERT INTO messages VALUES
(1,2,'Late check-in','2026-02-03 12:00',TRUE),
(2,1,'Parking','2026-02-02 09:00',FALSE),
(3,99,'Refund request','2026-02-23 18:30',FALSE),
(4,8,'Cancellation','2026-02-22 07:45',TRUE);

-- ===================== 1. REQUIRED QUERIES =====================

-- Q1: Every room with its count and summed totalprice of confirmed bookings; LEFT JOIN + COALESCE keeps rooms with none at 0.
SELECT r.id AS room_id, r.room_number, r.room_type,
       COUNT(b.id) AS confirmed_bookings,
       COALESCE(SUM(b.totalprice), 0) AS total_booked_value
FROM rooms r
LEFT JOIN bookings b ON b.room_id = r.id AND LOWER(b.status) = 'confirmed'
GROUP BY r.id, r.room_number, r.room_type
ORDER BY r.id;

-- Q2: Guests who have more than one booking (any status), using GROUP BY and HAVING.
SELECT g.id AS guest_id, g.firstname, g.lastname, COUNT(b.id) AS bookings
FROM guests g
JOIN bookings b ON b.guest_id = g.id
GROUP BY g.id, g.firstname, g.lastname
HAVING COUNT(b.id) > 1
ORDER BY g.id;

-- Q3: Rooms free for nights 12 and 13 March (checkout 14 March morning); a stay [checkin,checkout) blocks the range if checkin < 14th AND checkout > 12th, and a checkout on the 12th frees the room.
SELECT r.id AS room_id, r.room_number, r.room_type
FROM rooms r
WHERE NOT EXISTS (
  SELECT 1 FROM bookings b
  WHERE b.room_id = r.id
    AND LOWER(b.status) = 'confirmed'
    AND b.checkin  < DATE '2026-03-14'
    AND b.checkout > DATE '2026-03-12')
ORDER BY r.id;

-- Q4: Confirmed nights booked per room in March 2026: each stay is clipped to [2026-03-01, 2026-04-01) and negative lengths are floored at 0.
SELECT r.id AS room_id, r.room_number,
       COALESCE(SUM(GREATEST(LEAST(b.checkout, DATE '2026-04-01') - GREATEST(b.checkin, DATE '2026-03-01'), 0)), 0) AS march_nights
FROM rooms r
LEFT JOIN bookings b ON b.room_id = r.id AND LOWER(b.status) = 'confirmed'
GROUP BY r.id, r.room_number
ORDER BY r.id;

-- ===================== 2. DATA AUDIT =====================

-- A01: Duplicate room numbers (room_number should identify one physical room).
SELECT room_number, COUNT(*) AS rows_, STRING_AGG(id::text || ':' || room_type, ', ' ORDER BY id) AS rooms
FROM rooms GROUP BY room_number HAVING COUNT(*) > 1;

-- A02: Rooms with a NULL or non-positive nightly price (unbookable or bookable for free).
SELECT id, room_number, room_type, price_per_night FROM rooms WHERE price_per_night IS NULL OR price_per_night <= 0 ORDER BY id;

-- A03: Guests that are the same person by case-insensitive email (duplicate profile splits booking history).
SELECT LOWER(email) AS normalized_email, COUNT(*) AS profiles, STRING_AGG(id::text, ', ' ORDER BY id) AS guest_ids
FROM guests WHERE email IS NOT NULL GROUP BY LOWER(email) HAVING COUNT(*) > 1;

-- A04: Guests whose email is not even shaped like an address, or whose phone is missing.
SELECT id, firstname, lastname, email, phone FROM guests
WHERE email IS NULL OR email !~ '^[^@[:space:]]+@[^@[:space:]]+\.[^@[:space:]]+$' OR phone IS NULL ORDER BY id;

-- A05: Bookings whose checkout is not after checkin (reversed or zero-night stays) while still carrying a price and a confirmed status.
SELECT id, room_id, checkin, checkout, (checkout - checkin) AS nights, totalprice, status FROM bookings WHERE checkout <= checkin ORDER BY id;

-- A06: Confirmed bookings of the same room whose stays overlap (double booking); half-open intervals so same-day turnover is allowed.
SELECT a.room_id, a.id AS booking_a, a.checkin AS a_in, a.checkout AS a_out, b.id AS booking_b, b.checkin AS b_in, b.checkout AS b_out
FROM bookings a JOIN bookings b
  ON a.room_id = b.room_id AND a.id < b.id
 AND LOWER(a.status) = 'confirmed' AND LOWER(b.status) = 'confirmed'
 AND a.checkin < b.checkout AND b.checkin < a.checkout
 AND a.checkout > a.checkin AND b.checkout > b.checkin
ORDER BY a.room_id, a.id;

-- A07: Bookings pointing at a room or guest that does not exist (orphans).
SELECT b.id AS booking_id, 'room' AS missing_parent, b.room_id AS missing_id FROM bookings b LEFT JOIN rooms r ON r.id = b.room_id WHERE r.id IS NULL
UNION ALL
SELECT b.id, 'guest', b.guest_id FROM bookings b LEFT JOIN guests g ON g.id = b.guest_id WHERE g.id IS NULL
ORDER BY 1;

-- A08: Booking status values outside the lowercase vocabulary used elsewhere (confirmed, cancelled).
SELECT id, status FROM bookings WHERE status NOT IN ('confirmed', 'cancelled') ORDER BY id;

-- A09: Bookings whose stored total differs from nights x listed nightly rate (the sample has no fee or discount column).
SELECT b.id AS booking_id, b.room_id, (b.checkout - b.checkin) AS nights, r.price_per_night, (b.checkout - b.checkin) * r.price_per_night AS expected_total, b.totalprice AS stored_total, b.totalprice - (b.checkout - b.checkin) * r.price_per_night AS difference
FROM bookings b JOIN rooms r ON r.id = b.room_id
WHERE b.checkout > b.checkin AND b.totalprice <> (b.checkout - b.checkin) * r.price_per_night ORDER BY b.id;

-- A10: Identical captured charges for the same booking at the same second (duplicate capture, no idempotency key).
SELECT booking_id, amount, paid_at, COUNT(*) AS identical_rows, STRING_AGG(id::text, ', ' ORDER BY id) AS payment_ids
FROM payments WHERE status = 'captured' GROUP BY booking_id, amount, paid_at HAVING COUNT(*) > 1;

-- A11: Bookings where captured money exceeds the booking total (overcharge).
SELECT b.id AS booking_id, b.status, b.totalprice, SUM(p.amount) AS captured_total, SUM(p.amount) - b.totalprice AS excess
FROM bookings b JOIN payments p ON p.booking_id = b.id AND p.status = 'captured'
GROUP BY b.id, b.status, b.totalprice HAVING SUM(p.amount) > b.totalprice ORDER BY b.id;

-- A12: Payments whose booking does not exist (orphan payment).
SELECT p.id AS payment_id, p.booking_id, p.amount, p.status, p.paid_at FROM payments p LEFT JOIN bookings b ON b.id = p.booking_id WHERE b.id IS NULL ORDER BY p.id;

-- A13: Bookings flagged depositpaid = TRUE that have no captured payment at all (flag contradicts the ledger).
SELECT b.id AS booking_id, b.depositpaid, COALESCE(SUM(p.amount) FILTER (WHERE p.status = 'captured'), 0) AS captured_total, COUNT(*) FILTER (WHERE p.status = 'failed') AS failed_attempts
FROM bookings b LEFT JOIN payments p ON p.booking_id = b.id
GROUP BY b.id, b.depositpaid HAVING b.depositpaid AND COALESCE(SUM(p.amount) FILTER (WHERE p.status = 'captured'), 0) = 0 ORDER BY b.id;

-- A14: Cancelled bookings still holding captured money with no refund row (refund never recorded).
SELECT b.id AS booking_id, b.status, SUM(p.amount) AS captured_total, COUNT(*) FILTER (WHERE p.kind = 'refund') AS refund_rows
FROM bookings b JOIN payments p ON p.booking_id = b.id AND p.status = 'captured'
WHERE LOWER(b.status) = 'cancelled' GROUP BY b.id, b.status HAVING COUNT(*) FILTER (WHERE p.kind = 'refund') = 0;

-- A15: Messages whose guest does not exist (orphan message) plus how long they have been unread at 2026-03-01.
SELECT m.id AS message_id, m.guest_id, m.subject, m.is_read, TIMESTAMP '2026-03-01 00:00' - m.created_at AS unread_for
FROM messages m LEFT JOIN guests g ON g.id = m.guest_id WHERE g.id IS NULL ORDER BY m.id;

-- A16: Timeline contradictions: rows created before the guest profile existed, bookings created after check-in, payments captured before the booking existed.
SELECT 'booking before guest' AS problem, b.id AS row_id, b.created_at::text AS row_time, g.created_at::text AS compared_with FROM bookings b JOIN guests g ON g.id = b.guest_id WHERE b.created_at::date < g.created_at
UNION ALL
SELECT 'message before guest', m.id, m.created_at::text, g.created_at::text FROM messages m JOIN guests g ON g.id = m.guest_id WHERE m.created_at::date < g.created_at
UNION ALL
SELECT 'booking created after checkin', b.id, b.created_at::text, b.checkin::text FROM bookings b WHERE b.created_at::date > b.checkin
UNION ALL
SELECT 'payment before booking', p.id, p.paid_at::text, b.created_at::text FROM payments p JOIN bookings b ON b.id = p.booking_id WHERE p.paid_at < b.created_at
ORDER BY 1, 2;

-- A17: Same-person bookings hidden by the duplicate guest profile (guest 4 is guest 1 spelled with a capital R in the email).
SELECT LOWER(g.email) AS person, COUNT(b.id) AS bookings_across_profiles, STRING_AGG(b.id::text, ', ' ORDER BY b.id) AS booking_ids
FROM guests g JOIN bookings b ON b.guest_id = g.id GROUP BY LOWER(g.email) HAVING COUNT(DISTINCT g.id) > 1;

-- A18: Bug-report evidence for booking 2: its stay overlaps booking 1 in room 1 AND the guest was charged twice.
SELECT b.id AS booking_id, b.room_id, b.checkin, b.checkout, b.totalprice,
       (SELECT STRING_AGG(o.id::text, ',') FROM bookings o WHERE o.room_id = b.room_id AND o.id <> b.id AND LOWER(o.status) = 'confirmed' AND o.checkin < b.checkout AND b.checkin < o.checkout) AS overlapping_bookings,
       COUNT(p.id) AS captured_rows, STRING_AGG(p.id::text, ',' ORDER BY p.id) AS payment_ids, SUM(p.amount) AS captured_total, SUM(p.amount) - b.totalprice AS excess_charged
FROM bookings b JOIN payments p ON p.booking_id = b.id AND p.status = 'captured'
WHERE b.id = 2 GROUP BY b.id, b.room_id, b.checkin, b.checkout, b.totalprice;

-- ===================== PREVENTION (run only after the rows above are corrected) =====================
-- Each line names the audit it closes. Duplicate captures need a provider reference/idempotency key column to be enforceable.
-- ALTER TABLE rooms    ADD CONSTRAINT uq_room_number UNIQUE (room_number);                                   -- A01
-- ALTER TABLE rooms    ALTER COLUMN price_per_night SET NOT NULL, ADD CONSTRAINT ck_room_price CHECK (price_per_night > 0);  -- A02
-- CREATE UNIQUE INDEX uq_guest_email_ci ON guests (LOWER(email));                                           -- A03
-- ALTER TABLE guests   ADD CONSTRAINT ck_guest_email CHECK (email ~ '^[^@[:space:]]+@[^@[:space:]]+\.[^@[:space:]]+$'); -- A04
-- ALTER TABLE bookings ADD CONSTRAINT ck_stay_dates CHECK (checkout > checkin);                             -- A05
-- CREATE EXTENSION btree_gist;
-- ALTER TABLE bookings ADD CONSTRAINT ex_no_overlap EXCLUDE USING gist (room_id WITH =, daterange(checkin, checkout) WITH &&) WHERE (status = 'confirmed');  -- A06
-- ALTER TABLE bookings ADD CONSTRAINT fk_booking_room  FOREIGN KEY (room_id)  REFERENCES rooms(id);        -- A07
-- ALTER TABLE bookings ADD CONSTRAINT fk_booking_guest FOREIGN KEY (guest_id) REFERENCES guests(id);       -- A07
-- ALTER TABLE bookings ADD CONSTRAINT ck_status CHECK (status IN ('confirmed','cancelled'));                -- A08
-- ALTER TABLE payments ADD COLUMN provider_ref TEXT, ADD CONSTRAINT uq_provider_ref UNIQUE (provider_ref); -- A10
-- ALTER TABLE payments ADD CONSTRAINT fk_payment_booking FOREIGN KEY (booking_id) REFERENCES bookings(id); -- A12
-- ALTER TABLE messages ADD CONSTRAINT fk_message_guest FOREIGN KEY (guest_id) REFERENCES guests(id);       -- A15
-- A09 / A11 / A13 / A14 are cross-table rules: enforce in the payment service inside one transaction (or a deferred trigger) plus a nightly reconciliation job.
