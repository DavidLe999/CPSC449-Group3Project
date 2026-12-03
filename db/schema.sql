-- Drop existing tables, resets the schema
DROP TABLE IF EXISTS tickets;
DROP TABLE IF EXISTS seat_holds;
DROP TABLE IF EXISTS showtimes;
DROP TABLE IF EXISTS seats;
DROP TABLE IF EXISTS movies;
DROP TABLE IF EXISTS users;

-- Store customer and admin accounts with unique emails and hashed credentials
CREATE TABLE users (
    id INT PRIMARY KEY AUTO_INCREMENT,
    full_name VARCHAR(100) NOT NULL,
    email VARCHAR(150) UNIQUE NOT NULL,
    password_hash VARCHAR(255) NOT NULL,
    -- Restricts account permissions of customers.
    role ENUM('customer', 'admin') NOT NULL DEFAULT 'customer',
    -- Record when the account was created, current time by default
    created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP
);

-- Table to store the data for the catalog of movies available for showtime
CREATE TABLE movies (
    id INT PRIMARY KEY AUTO_INCREMENT,
    title VARCHAR(150) NOT NULL,
    description TEXT NULL,
    duration_minutes INT NOT NULL,
    rating VARCHAR(10) NOT NULL,
    created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP
);

-- Table stores auditoriums, start times, and ticket prices for each movie
CREATE TABLE showtimes (
    id INT PRIMARY KEY AUTO_INCREMENT,
    movie_id INT NOT NULL,
    auditorium VARCHAR(50) NOT NULL,
    starts_at DATETIME NOT NULL,
    price DECIMAL(10, 2) NOT NULL,
    FOREIGN KEY (movie_id) REFERENCES movies(id)
);

-- Table that stores the seating layout of a theatre auditorium
CREATE TABLE seats (
    id INT PRIMARY KEY AUTO_INCREMENT,
    auditorium VARCHAR(50) NOT NULL,
    row_label VARCHAR(5) NOT NULL,
    seat_number INT NOT NULL,
    -- Prevent duplicate seats
    UNIQUE (auditorium, row_label, seat_number)
);

-- Track seat holds/reservations grouped by a shared token for multi seat checkouts
CREATE TABLE seat_holds (
    id INT PRIMARY KEY AUTO_INCREMENT,
    -- Hold multiple seats of the same checkout
    hold_token VARCHAR(64) NOT NULL,
    user_id INT NOT NULL,
    showtime_id INT NOT NULL,
    seat_id INT NOT NULL,
    -- Tracks the hold lifecycle. ACTIVE (currently held), CONVERTED (bought), EXPIRED (timed out), or RELEASED (canceled)
    status ENUM('ACTIVE', 'CONVERTED', 'EXPIRED', 'RELEASED') NOT NULL DEFAULT 'ACTIVE',
    -- Timestamp when the temporary hold stops being valid and when it was held
    expires_at DATETIME NOT NULL,
    created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
    -- Speeds up lookups and updates for all holds sharing a hold_token
    INDEX idx_hold_token (hold_token),
    -- Speeds up availability and conflict checks by showtime, seat, and hold status
    INDEX idx_showtime_seat_status (showtime_id, seat_id, status),
    FOREIGN KEY (user_id) REFERENCES users(id),
    FOREIGN KEY (showtime_id) REFERENCES showtimes(id),
    FOREIGN KEY (seat_id) REFERENCES seats(id)
);

-- Record final purchase info and confirmations
CREATE TABLE tickets (
    id INT PRIMARY KEY AUTO_INCREMENT,
    user_id INT NOT NULL,
    showtime_id INT NOT NULL,
    seat_id INT NOT NULL,
    price_paid DECIMAL(10, 2) NOT NULL,
    purchased_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
    email_sent_at DATETIME NULL,
    UNIQUE (showtime_id, seat_id),
    FOREIGN KEY (user_id) REFERENCES users(id),
    FOREIGN KEY (showtime_id) REFERENCES showtimes(id),
    FOREIGN KEY (seat_id) REFERENCES seats(id)
);