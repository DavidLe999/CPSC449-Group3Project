-- Initial sample accounts with sample password hashes, hash done in the app
INSERT INTO users (full_name, email, password_hash, role) VALUES
    ('Tom Holland', 'tom@example.com', 'scrypt$test$placeholder_hash_1', 'customer'),
    ('LeBron James', 'lebron@example.com', 'scrypt$test$placeholder_hash_2', 'customer'),
    ('Emma Stone', 'emma@example.com', 'scrypt$test$placeholder_hash_3', 'admin');

-- Sample movie data
INSERT INTO movies (title, description, duration_minutes, rating) VALUES
    ('Spider-Man: Brand New Day', 'Action/fantasy sequel.', 135, 'PG-13'),
    ('Dune: Part Three', 'Sci-fi/Action sequel.', 155, 'PG-13');

-- Sample seat data for Auditorium A (Rows A and B, seats 1-4)
INSERT INTO seats (auditorium, row_label, seat_number) VALUES
    ('Auditorium A', 'A', 1),
    ('Auditorium A', 'A', 2),
    ('Auditorium A', 'A', 3),
    ('Auditorium A', 'A', 4),
    ('Auditorium A', 'B', 1),
    ('Auditorium A', 'B', 2),
    ('Auditorium A', 'B', 3),
    ('Auditorium A', 'B', 4);

-- Sample showtime data
INSERT INTO showtimes (movie_id, auditorium, starts_at, price) VALUES
    (1, 'Auditorium A', '2026-12-04 19:30:00', 16.50),
    (1, 'Auditorium A', '2026-12-04 22:15:00', 16.50),
    (2, 'Auditorium A', '2026-12-05 17:00:00', 14.00);