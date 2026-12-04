
-- Reset the database schema in foreign key dependency order.
DROP TABLE IF EXISTS seat_claims;
DROP TABLE IF EXISTS tickets;
DROP TABLE IF EXISTS orders;
DROP TABLE IF EXISTS seat_holds;
DROP TABLE IF EXISTS holds;
DROP TABLE IF EXISTS showtimes;
DROP TABLE IF EXISTS seats;
DROP TABLE IF EXISTS auditoriums;
DROP TABLE IF EXISTS movies;
DROP TABLE IF EXISTS users;

-- User accounts
CREATE TABLE users (
    id INT PRIMARY KEY AUTO_INCREMENT,
    full_name VARCHAR(100) NOT NULL,
    email VARCHAR(254) NOT NULL UNIQUE,
    password_hash VARCHAR(255) NOT NULL,
    role ENUM('user', 'admin') NOT NULL DEFAULT 'user',
    created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP
) ENGINE=InnoDB;

-- Movie catalog
CREATE TABLE movies (
    id INT PRIMARY KEY AUTO_INCREMENT,
    title VARCHAR(150) NOT NULL,
    description TEXT NULL,
    duration_minutes INT NOT NULL,
    rating VARCHAR(10) NULL,
    created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
    CHECK (duration_minutes > 0)
) ENGINE=InnoDB;

-- Theater auditoriums
CREATE TABLE auditoriums (
    id INT PRIMARY KEY AUTO_INCREMENT,
    name VARCHAR(50) NOT NULL UNIQUE
) ENGINE=InnoDB;

-- Physical seats
CREATE TABLE seats (
    id INT PRIMARY KEY AUTO_INCREMENT,
    auditorium_id INT NOT NULL,
    row_label VARCHAR(5) NOT NULL,
    seat_number INT NOT NULL,
    UNIQUE (auditorium_id, row_label, seat_number),
    FOREIGN KEY (auditorium_id) REFERENCES auditoriums(id),
    CHECK (seat_number > 0)
) ENGINE=InnoDB;

-- Movie screenings
CREATE TABLE showtimes (
    id INT PRIMARY KEY AUTO_INCREMENT,
    movie_id INT NOT NULL,
    auditorium_id INT NOT NULL,
    starts_at DATETIME NOT NULL,
    price DECIMAL(10, 2) NOT NULL,
    created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (movie_id) REFERENCES movies(id),
    FOREIGN KEY (auditorium_id) REFERENCES auditoriums(id),
    CHECK (price > 0)
) ENGINE=InnoDB;

-- Temporary reservations
CREATE TABLE holds (
    id INT PRIMARY KEY AUTO_INCREMENT,
    user_id INT NOT NULL,
    showtime_id INT NOT NULL,
    status ENUM(
        'active', 'confirmed', 'expired', 'released'
    ) NOT NULL DEFAULT 'active',
    expires_at DATETIME NOT NULL,
    created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (user_id) REFERENCES users(id),
    FOREIGN KEY (showtime_id) REFERENCES showtimes(id),
    INDEX idx_hold_expiry (status, expires_at),
    INDEX idx_user_showtime (user_id, showtime_id, status)
) ENGINE=InnoDB;

-- Completed purchases
CREATE TABLE orders (
    id INT PRIMARY KEY AUTO_INCREMENT,
    user_id INT NOT NULL,
    showtime_id INT NOT NULL,
    hold_id INT NOT NULL UNIQUE,
    total DECIMAL(10, 2) NOT NULL,
    status ENUM('paid', 'cancelled') NOT NULL DEFAULT 'paid',
    email_status ENUM(
        'pending', 'sent', 'failed'
    ) NOT NULL DEFAULT 'pending',
    created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
    cancelled_at DATETIME NULL,
    FOREIGN KEY (user_id) REFERENCES users(id),
    FOREIGN KEY (showtime_id) REFERENCES showtimes(id),
    FOREIGN KEY (hold_id) REFERENCES holds(id)
) ENGINE=InnoDB;

-- Individual purchased tickets
CREATE TABLE tickets (
    id INT PRIMARY KEY AUTO_INCREMENT,
    order_id INT NOT NULL,
    showtime_id INT NOT NULL,
    seat_id INT NOT NULL,
    code VARCHAR(64) NOT NULL UNIQUE,
    price DECIMAL(10, 2) NOT NULL,
    purchased_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (order_id) REFERENCES orders(id),
    FOREIGN KEY (showtime_id) REFERENCES showtimes(id),
    FOREIGN KEY (seat_id) REFERENCES seats(id),
    UNIQUE (order_id, seat_id)
) ENGINE=InnoDB;

-- Current seat occupancy: reserved or purchased
CREATE TABLE seat_claims (
    showtime_id INT NOT NULL,
    seat_id INT NOT NULL,
    hold_id INT NOT NULL,
    ticket_id INT NULL,  -- NULL while held, set once sold
    PRIMARY KEY (showtime_id, seat_id),
    FOREIGN KEY (showtime_id) REFERENCES showtimes(id),
    FOREIGN KEY (seat_id) REFERENCES seats(id),
    FOREIGN KEY (hold_id) REFERENCES holds(id),
    FOREIGN KEY (ticket_id) REFERENCES tickets(id),
    INDEX idx_claim_hold (hold_id),
    INDEX idx_claim_ticket (ticket_id)
) ENGINE=InnoDB;
