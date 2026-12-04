
-- Sample movie catalog
INSERT INTO movies
    (title, description, duration_minutes, rating)
VALUES
    ('Spider-Man: Brand New Day', 'Action fantasy sequel.', 135, 'PG-13'),
    ('Dune: Part Three', 'Science fiction adventure.', 155, 'PG-13'),
    ('Orbit Nine', 'A journey through outer space.', 110, 'PG');

-- Sample auditoriums
INSERT INTO auditoriums (name)
VALUES ('Hall A'), ('Hall B');

-- Hall A: 5 rows with 10 seats each
INSERT INTO seats (auditorium_id, row_label, seat_number)
SELECT 1, r.row_label, n.seat_number
FROM (
    SELECT 'A' AS row_label
    UNION ALL SELECT 'B'
    UNION ALL SELECT 'C'
    UNION ALL SELECT 'D'
    UNION ALL SELECT 'E'
) AS r
CROSS JOIN (
    SELECT 1 AS seat_number
    UNION ALL SELECT 2
    UNION ALL SELECT 3
    UNION ALL SELECT 4
    UNION ALL SELECT 5
    UNION ALL SELECT 6
    UNION ALL SELECT 7
    UNION ALL SELECT 8
    UNION ALL SELECT 9
    UNION ALL SELECT 10
) AS n
ORDER BY r.row_label, n.seat_number;

-- Hall B: 4 rows with 8 seats each
INSERT INTO seats (auditorium_id, row_label, seat_number)
SELECT 2, r.row_label, n.seat_number
FROM (
    SELECT 'A' AS row_label
    UNION ALL SELECT 'B'
    UNION ALL SELECT 'C'
    UNION ALL SELECT 'D'
) AS r
CROSS JOIN (
    SELECT 1 AS seat_number
    UNION ALL SELECT 2
    UNION ALL SELECT 3
    UNION ALL SELECT 4
    UNION ALL SELECT 5
    UNION ALL SELECT 6
    UNION ALL SELECT 7
    UNION ALL SELECT 8
) AS n
ORDER BY r.row_label, n.seat_number;

-- Sample showtimes relative to the current date
INSERT INTO showtimes
    (movie_id, auditorium_id, starts_at, price)
VALUES
    (1, 1, UTC_TIMESTAMP() + INTERVAL 1 DAY, 12.50),
    (1, 1, UTC_TIMESTAMP() + INTERVAL 2 DAY, 12.50),
    (2, 2, UTC_TIMESTAMP() + INTERVAL 1 DAY, 14.00);
