# CPSC449-Group3Project
 Team <G3>: <Steve Dang>, <David Le>, <Ryen Arias>, <Brittany>

# Overview:
 
The Movie Ticket Service is a RESTful back-end application
built using Python, Flask, and MySQL. It allows users to
browse movies and showtimes, check seat availability,
temporarily reserve seats, and purchase tickets.

The system is designed to prevent double booking when
multiple users attempt to reserve the same seat. Users
can reserve multiple seats under a shared expiration time
and receive an email confirmation after completing their
purchase.

The project focuses on secure authentication, database
integrity, concurrency control, and scalability.

## Setup (clean machine)

### Prerequisites

- Python 3
- MySQL Server
- Git

### 1. Clone the repository

```bash
git clone https://github.com/DavidLe999/CPSC449-Group3Project.git
cd CPSC449-Group3Project
```

### 2. Create and activate a virtual environment

Windows (PowerShell):

```powershell
py -m venv .venv
.\.venv\Scripts\Activate.ps1
```

macOS/Linux:

```bash
python3 -m venv .venv
source .venv/bin/activate
```

### 3. Install dependencies

```bash
pip install -r requirements.txt
```

### 4. Configure environment variables

Windows:

```powershell
Copy-Item .env.example .env
```

macOS/Linux:

```bash
cp .env.example .env
```

Edit the `.env` file and configure the following:

- `SECRET_KEY`
- `JWT_SECRET`
- `MYSQL_HOST`
- `MYSQL_PORT`
- `MYSQL_USER`
- `MYSQL_PASSWORD`
- `MYSQL_DB`
- `MYSQL_TEST_DB`

Use randomly generated secret keys of at least 32 characters.
Do not commit the `.env` file to GitHub.

### 5. Create the databases

Log in to MySQL:

```bash
mysql -u root -p
```

Run the following SQL commands:

```sql
CREATE DATABASE IF NOT EXISTS ticketing_dev;
CREATE DATABASE IF NOT EXISTS ticketing_test;

CREATE USER IF NOT EXISTS 'ticketing'@'localhost'
IDENTIFIED BY 'your-password';

GRANT ALL PRIVILEGES ON ticketing_dev.*
TO 'ticketing'@'localhost';

GRANT ALL PRIVILEGES ON ticketing_test.*
TO 'ticketing'@'localhost';

FLUSH PRIVILEGES;
EXIT;
```

Make sure the database credentials match your `.env` file.

Initialize and seed the development database:

```bash
python -m scripts.init_db
```

### 6. Run the application

```bash
python run.py
```

The application runs at http://127.0.0.1:5000.

To verify that the application and database are running,
visit http://127.0.0.1:5000/api/v1/health.

### 7. Run automated tests

Open another terminal, activate the virtual environment,
and run:

```bash
pytest
```

The tests use a separate test database to avoid modifying
development data.  ```

## Project Structure

```text
CPSC449-Group3Project/
├── app/
│   ├── __init__.py       # Flask application factory
│   ├── auth.py           # Authentication and authorization
│   ├── db.py             # Database connection and queries
│   ├── errors.py         # Error handling
│   ├── email.py          # Email confirmation service
│   ├── web.py            # Request validation
│   ├── users.py          # User management
│   ├── movies.py         # Movie catalog
│   ├── auditoriums.py    # Auditorium and seat information
│   ├── showtimes.py      # Showtime management
│   ├── holds.py          # Temporary seat reservations
│   └── orders.py         # Ticket purchases and cancellations
├── db/
│   ├── schema.sql        # Database tables and relationships
│   └── seed.sql          # Sample database records
├── scripts/
│   └── init_db.py        # Database initialization
├── tests/                # Automated pytest tests
├── config.py             # Application configuration
├── run.py                # Application entry point
├── requirements.txt      # Python dependencies
├── .env.example          # Environment configuration template
├── .gitignore
└── README.md
```
## Database Design

The application uses MySQL as its relational database.
The database consists of nine tables that manage users,
movies, showtimes, seat reservations, and ticket purchases.

| Table | Purpose |
| --- | --- |
| users | Stores user accounts, password hashes, and roles. |
| movies | Stores movie titles, descriptions, ratings, and durations. |
| auditoriums | Stores auditorium information. |
| seats | Stores individual seats within each auditorium. |
| showtimes | Stores movie screening times, locations, and prices. |
| holds | Manages temporary seat reservations and expiration times. |
| seat_claims | Tracks seat claims and prevents double booking. |
| orders | Stores purchase information and order status. |
| tickets | Stores individual purchased tickets. |

### Data Integrity and Concurrency

- Primary and foreign keys maintain relationships between tables.
- Unique constraints prevent duplicate seat claims for the same showtime.
- Database transactions ensure that multiple-seat reservations
  succeed or fail together.
- Temporary seat holds expire after 10 minutes by default.
- Database indexes improve reservation and availability queries.
- Failed checkout transactions are rolled back to maintain
  data consistency.

## Authentication and Authorization

The application uses JSON Web Tokens (JWT) to authenticate
users and control access to protected endpoints.

### Authentication

- Users register with an email address and password.
- Passwords are securely hashed and salted using Werkzeug.
- Successful login returns a signed JWT.
- Tokens expire after 60 minutes by default.
- Protected endpoints require the following HTTP header:

```http
Authorization: Bearer <token>
```

### User Roles

| Role | Permissions |
| --- | --- |
| User | Browse movies, reserve seats, purchase tickets, and manage their own orders. |
| Admin | Manage movies, showtimes, users, and access administrative resources. |

### Security Measures

- Passwords are never stored in plaintext.
- Parameterized SQL queries help prevent SQL injection.
- Role-based authorization restricts administrative endpoints.
- Ownership checks prevent users from accessing other users' private reservations and orders.
- Secret keys and database credentials are stored in environment variables.

### Authentication Errors

| Status Code | Description |
| --- | --- |
| 401 Unauthorized | Missing, invalid, or expired authentication token. |
| 403 Forbidden | Authenticated user does not have the required permissions. |

## API Endpoints

All API endpoints use the `/api/v1` prefix and communicate
using JSON.

### Authentication and Users

| Method | Endpoint | Access | Description |
| --- | --- | --- | --- |
| POST | /auth/register | Public | Register a new user |
| POST | /auth/login | Public | Authenticate and receive a JWT |
| GET | /auth/me | Authenticated | View current user information |
| GET | /users | Admin | List users |
| PATCH | /users/{id} | Admin | Update a user's role |

### Movies

| Method | Endpoint | Access | Description |
| --- | --- | --- | --- |
| GET | /movies | Public | List movies with pagination and search |
| GET | /movies/{id} | Public | View movie details |
| POST | /movies | Admin | Create a movie |
| PUT | /movies/{id} | Admin | Replace movie information |
| PATCH | /movies/{id} | Admin | Update movie information |
| DELETE | /movies/{id} | Admin | Delete a movie |

### Auditoriums and Showtimes

| Method | Endpoint | Access | Description |
| --- | --- | --- | --- |
| GET | /auditoriums | Public | List auditoriums |
| GET | /auditoriums/{id} | Public | View auditorium and seat information |
| GET | /showtimes | Public | List and filter showtimes |
| GET | /showtimes/{id} | Public | View showtime details |
| POST | /showtimes | Admin | Create a showtime |
| PATCH | /showtimes/{id} | Admin | Update a showtime |
| DELETE | /showtimes/{id} | Admin | Delete a showtime |
| GET | /showtimes/{id}/seats | Public | Check seat availability |

### Seat Reservations

| Method | Endpoint | Access | Description |
| --- | --- | --- | --- |
| POST | /showtimes/{id}/holds | Authenticated | Temporarily reserve seats |
| GET | /holds | Authenticated | List accessible reservations |
| GET | /holds/{id} | Owner/Admin | View reservation details |
| DELETE | /holds/{id} | Owner/Admin | Release reserved seats |

### Orders and Tickets

| Method | Endpoint | Access | Description |
| --- | --- | --- | --- |
| POST | /orders | Authenticated | Purchase reserved seats |
| GET | /orders | Authenticated | List accessible orders |
| GET | /orders/{id} | Owner/Admin | View order details |
| PATCH | /orders/{id} | Owner/Admin | Cancel an order |
| GET | /orders/{id}/tickets | Owner/Admin | View purchased tickets |

### System Health

| Method | Endpoint | Access | Description |
| --- | --- | --- | --- |
| GET | /health | Public | Check application and database health |

## Example Requests

The following examples demonstrate the movie ticket
reservation and purchasing workflow.

### 1. Register a user

```powershell
curl.exe -X POST http://127.0.0.1:5000/api/v1/auth/register `
  -H "Content-Type: application/json" `
  -d '{\"email\":\"customer@example.com\",\"password\":\"ExamplePassword123\"}'
```

### 2. Log in

```powershell
curl.exe -X POST http://127.0.0.1:5000/api/v1/auth/login `
  -H "Content-Type: application/json" `
  -d '{\"email\":\"customer@example.com\",\"password\":\"ExamplePassword123\"}'
```

Copy the JWT returned in the response and replace
`YOUR_TOKEN` in the following authenticated requests.

### 3. Browse movies

```powershell
curl.exe "http://127.0.0.1:5000/api/v1/movies"
```

Browse movies with pagination:

```powershell
curl.exe "http://127.0.0.1:5000/api/v1/movies?page=1&limit=2"
```

### 4. View showtimes

```powershell
curl.exe http://127.0.0.1:5000/api/v1/showtimes
```

### 5. Check seat availability

```powershell
curl.exe http://127.0.0.1:5000/api/v1/showtimes/1/seats
```

### 6. Reserve seats

```powershell
curl.exe -X POST http://127.0.0.1:5000/api/v1/showtimes/1/holds `
  -H "Authorization: Bearer YOUR_TOKEN" `
  -H "Content-Type: application/json" `
  -d '{\"seat_ids\":[1,2]}'
```

A successful reservation returns HTTP 201 Created.
If a requested seat is unavailable, the server returns
HTTP 409 Conflict.

### 7. Purchase tickets

```powershell
curl.exe -X POST http://127.0.0.1:5000/api/v1/orders `
  -H "Authorization: Bearer YOUR_TOKEN" `
  -H "Content-Type: application/json" `
  -d '{\"hold_id\":1}'
```

Replace the hold ID with the ID returned by the reservation
request. Successful checkout creates an order and tickets
and attempts to send an email confirmation.

### 8. View orders

```powershell
curl.exe http://127.0.0.1:5000/api/v1/orders `
  -H "Authorization: Bearer YOUR_TOKEN"
```

### 9. Cancel an order

```powershell
curl.exe -X PATCH http://127.0.0.1:5000/api/v1/orders/1 `
  -H "Authorization: Bearer YOUR_TOKEN" `
  -H "Content-Type: application/json" `
  -d '{\"status\":\"cancelled\"}'
```

Replace example IDs with the IDs returned by the API.

## Error Format

The API returns consistent JSON error responses containing
an error code, a descriptive message, and additional details
when applicable.

### Example Error Response

```json
{
  "code": "seat_unavailable",
  "message": "One or more requested seats are unavailable.",
  "details": {}
}
```

### HTTP Status Codes

| Status Code | Description |
| --- | --- |
| 200 OK | Request completed successfully |
| 201 Created | Resource created successfully |
| 204 No Content | Resource deleted successfully |
| 400 Bad Request | Invalid or malformed request |
| 401 Unauthorized | Missing or invalid authentication |
| 403 Forbidden | Insufficient permissions |
| 404 Not Found | Requested resource does not exist |
| 405 Method Not Allowed | Unsupported HTTP method |
| 409 Conflict | Resource conflict or unavailable seat |
| 422 Unprocessable Entity | Input validation failed |
| 500 Internal Server Error | Unexpected server error |

The application uses centralized error handling to maintain
consistent responses across endpoints and prevent sensitive
internal information from being exposed to clients.

## Automated Testing

The project uses pytest to verify API functionality,
authentication, database integrity, and concurrency control.

Tests run against a separate MySQL test database
(`ticketing_test`) to avoid modifying development data.

### Running the Tests

```bash
pytest -v
```

### Test Coverage

| Test Category | Number of Tests |
| --- | ---: |
| Authentication and Authorization | 12 |
| Movie Catalog and Showtimes | 13 |
| Error Handling | 5 |
| Seat Reservations | 11 |
| Orders and Tickets | 9 |
| **Total** | **50** |

### Key Test Scenarios

- User registration, login, and JWT validation.
- Role-based permissions and resource ownership.
- Input validation and consistent error responses.
- Movie pagination, searching, and filtering.
- Concurrent seat reservations and double-booking prevention.
- Automatic expiration of temporary seat holds.
- Transaction rollback when checkout fails.
- Order cancellation and seat release.
- Email confirmation failure handling.

### Concurrency Testing

The concurrency test simulates ten users attempting to
reserve the same seat simultaneously. Only one reservation
succeeds, while the remaining nine requests receive
HTTP 409 Conflict.

### Database Isolation

The test database is reset before each test to ensure
consistent and independent test results.

## Scaling Analysis

During a popular movie release, the application may need
to handle hundreds or thousands of concurrent users browsing
showtimes, checking seat availability, and purchasing tickets.

For example, if 1,000 users refresh seat availability every
5 seconds, the application would receive approximately
200 seat availability requests per second.

### Potential Bottlenecks

- High database query volume.
- Multiple users competing for the same seats.
- Database lock contention during reservations.
- Limited application server capacity.
- Database connection overhead.
- Email confirmation delays during checkout.

### Current Scaling and Reliability Measures

- Database indexes improve query performance.
- Database transactions maintain data consistency.
- Unique constraints prevent duplicate seat claims.
- Temporary seat holds expire to release unused reservations.
- Pagination limits the amount of data returned per request.
- HTTP caching reduces repeated movie catalog requests.

### Proposed Scaling Improvements

| Strategy | Benefit | Trade-off |
| --- | --- | --- |
| Redis caching | Reduces repeated database queries | Potentially stale data |
| Load balancing | Distributes requests across multiple application servers | Additional infrastructure |
| Connection pooling | Reduces database connection overhead | Requires connection management |
| Background email processing | Reduces checkout response time | Requires a task queue and workers |
| WebSockets | Provides real-time seat availability updates | Additional connection management |

### Concurrency Control

When multiple users attempt to reserve the same seat,
database transactions and unique constraints ensure that
only one user can successfully claim it.

If any seat in a multiple-seat reservation is unavailable,
the entire reservation fails to prevent partial bookings.

### Future Improvements

- Conduct load testing with large numbers of concurrent users.
- Implement distributed caching with Redis.
- Deploy multiple application instances behind a load balancer.
- Implement real-time seat availability updates.
- Process confirmation emails asynchronously.

## Team
| Member | Role | GitHub |
|---|---|---|
| David Le | API Lead | @DavidLe999 |
| Ryen Arias | Database Lead | @RyenArias |
| STEVE DANG | Security & QA Lead | @MaWon15 |
| Brittany Chavez Avila | Documentation & Scaling Lead | @Brittanychavezavila |

### Who works on what

** David Le — API (Pack 1)**
- [ ] Project skeleton: application factory, blueprints, `/api/v1` routes
- [ ] Movies endpoints (full CRUD)
- [ ] Seats endpoints (full CRUD)
- [ ] Input validation and one consistent JSON error format
- [ ] Pagination on the movies list

** Ryen Arias — Database (Pack 2)**
- [ ] MySQL schema (movies, seats, users, bookings) with relationships
- [ ] Seed script with sample data
- [ ] Booking endpoints with the seat-hold **transaction**
- [ ] Seat hold expiry

** STEVE DANG — Security & QA (Pack 3)**
- [ ] Register and login
- [ ] Salted password hashing
- [ ] Roles (admin, customer) and ownership rules
- [ ] Secrets in `.env`, plus `.env.example`
- [ ] pytest suite: success, validation failure, 401/403, with a separate test configuration

** Brittany Chavez Avila — Documentation & Scaling (Pack 4)**
- [ ] This README, tested on a clean machine
- [ ] Example curl requests for every endpoint
- [ ] Scaling analysis
- [ ] Report assembly (PDF)
- [ ] PowerPoint slides

### Shared by everyone
- [ ] Commit your own work to GitHub, on your own branch
- [ ] Write the report section for your own area
- [ ] Present (every member speaks on 12/5)
- [ ] Submit your own peer evaluation (11/21)
- [ ] AI disclosure, if anyone used AI
