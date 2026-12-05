# Movie Ticketing Service

**CPSC 449-06 — Web Back-End Engineering | Group 3 | Fall 2026**

## Overview

Our project is a RESTful back-end service for browsing movies, checking seat availability, reserving seats, and purchasing movie tickets. Users can temporarily hold multiple seats for a showtime under one reservation. All seats in that reservation share the same expiration time. Once checkout is completed, the service creates an order and individual tickets with unique codes and generates an email confirmation.

The main problem we address is double-booking when multiple users attempt to reserve the same seat. MySQL transactions and database constraints keep seat reservations consistent, even when requests arrive concurrently.

### Core features

- User registration, login, and role-based access control
- Movie and showtime management
- Auditorium and seat browsing
- Live seat availability
- Temporary, all-or-nothing seat holds (10 minutes by default, up to 8 seats)
- Order checkout, ticket generation, and cancellation before the showtime starts
- Ticket confirmation emails
- Pagination, filtering, and consistent JSON errors

Checkout records a purchase in the database; no external payment gateway is integrated.

## Technology stack

| Technology | Purpose |
|---|---|
| Python | Back-end implementation |
| Flask | REST API and application factory |
| MySQL 8 | Persistent relational storage |
| PyMySQL | Database access |
| PyJWT | JWT authentication |
| Werkzeug | Salted password hashing |
| pytest | Automated testing |
| Git and GitHub | Version control and collaboration |

## Setup (clean machine)

### 1. Requirements

- Python 3.12 or newer
- MySQL 8.0.16 or newer (CHECK constraints are used)
- Git
- Bash (Git Bash or WSL on Windows) for the demo commands below

### 2. Clone the repository

```bash
git clone https://github.com/DavidLe999/CPSC449-Group3Project.git
cd CPSC449-Group3Project
```

### 3. Create a virtual environment and install dependencies

macOS, Linux, or Git Bash:

```bash
python3 -m venv venv
source venv/bin/activate  # macOS/Linux
# On Windows Git Bash, use: source venv/Scripts/activate
pip install -r requirements.txt
```

Windows PowerShell:

```powershell
py -m venv venv
.\venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
```

If PowerShell blocks activation, run `Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass` in that terminal and try again.

### 4. Configure the environment

```bash
cp .env.example .env
```

In PowerShell, use `Copy-Item .env.example .env` instead. Open `.env` and replace the example secrets and database password. Generate two independent random secrets:

```bash
python -c "import secrets; print(secrets.token_hex(32)); print(secrets.token_hex(32))"
```

Use one for `SECRET_KEY` and the other for `JWT_SECRET`. The application requires a nonempty Flask secret and a JWT secret of at least 32 characters. Never commit `.env` or real credentials.

| Variable | Purpose | Default/example |
|---|---|---|
| `APP_ENV` | Environment | `development` |
| `SECRET_KEY` | Flask secret | Generate a random value |
| `JWT_SECRET` | JWT signing secret | Generate a random value |
| `JWT_EXPIRES_MINUTES` | Token lifetime | `60` |
| `MYSQL_HOST` / `MYSQL_PORT` | Database server | `127.0.0.1` / `3306` |
| `MYSQL_USER` / `MYSQL_PASSWORD` | Application database credentials | `ticketing` / your password |
| `MYSQL_DB` | Development database | `ticketing_dev` |
| `MYSQL_TEST_DB` | Separate test database | `ticketing_test` |
| `MYSQL_CONNECT_TIMEOUT` | Connection timeout in seconds | `5` |
| `HOLD_TTL_SECONDS` | Reservation lifetime | `600` |
| `MAX_SEATS_PER_HOLD` | Maximum seats per hold | `8` |
| `EMAIL_BACKEND` | Email implementation | `console` |
| `SMTP_HOST`, `SMTP_PORT`, `SMTP_USER`, `SMTP_PASSWORD`, `MAIL_FROM` | SMTP settings | Configure for real email delivery |
| `SEED_ADMIN_EMAIL`, `SEED_ADMIN_PASSWORD` | Example admin credentials for manual demo setup | Choose local values |

The default console email backend prints confirmations in the server terminal rather than delivering real email. Tests use a fake sender. SMTP delivery requires valid SMTP settings.

### 5. Create the MySQL databases and application user

Start MySQL and log in as a database administrator:

```bash
mysql -u root -p
```

Run the following SQL, replacing the example password with the password in `.env`:

```sql
CREATE DATABASE IF NOT EXISTS ticketing_dev CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;
CREATE DATABASE IF NOT EXISTS ticketing_test CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;
CREATE USER IF NOT EXISTS 'ticketing'@'localhost' IDENTIFIED BY 'your-local-password';
GRANT ALL PRIVILEGES ON ticketing_dev.* TO 'ticketing'@'localhost';
GRANT ALL PRIVILEGES ON ticketing_test.* TO 'ticketing'@'localhost';
FLUSH PRIVILEGES;
EXIT;
```

If the account already exists, make sure its password matches `.env` (use `ALTER USER` if necessary).

### 6. Initialize the development database

```bash
python -m scripts.init_db
```

This runs `db/schema.sql` and `db/seed.sql`. **It drops and recreates the project tables, so only run it against a disposable development database.** The sample data contains three movies, two auditoriums (50 seats in Hall A and 32 in Hall B), and three future showtimes. No user or admin accounts are created by the seed script.

### 7. Start the server

```bash
flask --app run run --port 5001
```

In another terminal:

```bash
curl -i http://127.0.0.1:5001/api/v1/health
```

Expected response (HTTP 200):

```json
{"status":"ok","database":"up"}
```

The API base URL is `http://127.0.0.1:5001/api/v1`. The Flask development server is intended for local use, not production deployment.

### 8. Run automated tests

```bash
python -m pytest -q
python -m pytest -k race -v
```

The suite contains 50 test cases. The expected result is `50 passed`; run the suite on the final checkout to confirm. The tests recreate the schema in the separate test database and reset sample data before each test. Do not point the test configuration at a database containing important data.

## System architecture

```mermaid
flowchart LR
    C[Client] -->|HTTP / JSON| A[Flask REST API /api/v1]
    A -->|PyMySQL| D[(MySQL)]
    A --> E[Email service]
```

The application factory registers blueprints for authentication, users, movies, auditoriums, showtimes, holds, and orders. Each request opens a database connection when needed and closes it at teardown. The email service runs after the checkout transaction commits.

## Database design

| Table | Purpose |
|---|---|
| `users` | Accounts, password hashes, and roles |
| `movies` | Movie catalog |
| `auditoriums` | Theater rooms |
| `seats` | Physical seats within each auditorium |
| `showtimes` | Movie screenings, start times, and prices |
| `holds` | Temporary reservations with a shared expiration |
| `seat_claims` | Current held or sold seats for each showtime |
| `orders` | Purchases, totals, order and email statuses |
| `tickets` | Individual tickets, codes, prices, and purchase times |

```mermaid
erDiagram
    USERS ||--o{ HOLDS : creates
    USERS ||--o{ ORDERS : purchases
    MOVIES ||--o{ SHOWTIMES : screens
    AUDITORIUMS ||--o{ SHOWTIMES : hosts
    AUDITORIUMS ||--o{ SEATS : contains
    SHOWTIMES ||--o{ HOLDS : has
    SHOWTIMES ||--o{ ORDERS : has
    SHOWTIMES ||--o{ TICKETS : has
    SHOWTIMES ||--o{ SEAT_CLAIMS : has
    SEATS ||--o{ SEAT_CLAIMS : claimed
    SEATS ||--o{ TICKETS : assigned
    HOLDS ||--o{ SEAT_CLAIMS : groups
    HOLDS ||--o| ORDERS : converts_to
    ORDERS ||--o{ TICKETS : contains
    TICKETS o|--o{ SEAT_CLAIMS : references
```

### Seat reservation and checkout

- `seat_claims` uses `PRIMARY KEY (showtime_id, seat_id)` to prevent duplicate claims for the same screening.
- A hold groups multiple claims under one `hold_id`. Its status can be `active`, `confirmed`, `expired`, or `released`.
- `seat_claims.ticket_id` is NULL while a seat is held and references a ticket once sold.
- `UNIQUE (auditorium_id, row_label, seat_number)` keeps physical seats unique within an auditorium.
- `UNIQUE (order_id, seat_id)` prevents duplicate tickets within an order. The unique `orders.hold_id` prevents repeated checkout of a hold.
- A failed seat insertion rolls back the entire reservation. Checkout updates the hold and creates the order, tickets, and ticket references in one transaction.
- Expired holds appear unavailable for checkout and their seats appear available on the seat map. Expired claims are cleaned up during reservation operations. Cancelling an order removes its seat claims while preserving purchase history.
- Email failure does not roll back a completed order. `orders.email_status` records `pending`, `sent`, or `failed`.

Indexes include `idx_hold_expiry (status, expires_at)`, `idx_user_showtime (user_id, showtime_id, status)`, `idx_claim_hold (hold_id)`, and `idx_claim_ticket (ticket_id)`.

## Project structure

```text
app/
  __init__.py       Application factory, health endpoint, response headers
  auth.py           Registration, login, JWT and authorization helpers
  users.py          Admin user management
  movies.py         Movie CRUD and movie showtimes
  auditoriums.py    Auditorium and seat browsing
  showtimes.py      Showtimes, seat map, expiration cleanup
  holds.py          Reservation creation, retrieval and release
  orders.py         Checkout, tickets, cancellation and email confirmation
  email.py          Console, fake and SMTP email backends
  db.py             MySQL connections and transactions
  errors.py         Consistent JSON error responses
  web.py            Validation, pagination and cache headers
  api.py            Additional API module (not registered by the factory)
  movies/           Additional movie blueprint source
  orders/           Additional order blueprint source
  showtimes/        Additional showtime blueprint source
config.py           Environment-based configuration
db/schema.sql      Database schema
db/seed.sql        Sample catalog and seating data
scripts/init_db.py  Database initialization
tests/             Automated tests
run.py              Application entry point
requirements.txt    Python dependencies
.env.example        Example environment configuration
```

The application factory uses the top-level blueprint modules listed above; the additional nested blueprint files are not registered by it.

## Authentication and authorization

Registration requires `email`, `full_name`, and a password of at least eight characters. Emails are normalized to lowercase, and passwords are stored as salted hashes. Registration always creates a `user` account.

Login returns a signed JWT in the `access_token` field. Include it on protected requests:

```text
Authorization: Bearer <access_token>
```

- `user`: Can reserve seats and purchase tickets, and access or cancel their own reservations and orders.
- `admin`: Can manage movies and showtimes, list users, change user roles, and access other users' holds and orders.

The current role is read from the database on protected requests. Missing or invalid tokens return HTTP 401; insufficient permissions return HTTP 403.

## API endpoints

All paths below use the `/api/v1` prefix.

| Method | Path | Access | Description |
|---|---|---|---|
| GET | `/health` | Public | API and database health |
| POST | `/auth/register` | Public | Create account |
| POST | `/auth/login` | Public | Obtain JWT |
| GET | `/auth/me` | Authenticated | Current account |
| GET | `/movies` | Public | Paginated catalog; optional `q` search |
| GET | `/movies/{id}` | Public | Movie detail |
| GET | `/movies/{id}/showtimes` | Public | Upcoming showtimes for a movie |
| POST | `/movies` | Admin | Create movie |
| PUT, PATCH | `/movies/{id}` | Admin | Replace or update movie |
| DELETE | `/movies/{id}` | Admin | Delete movie without showtimes |
| GET | `/auditoriums` | Public | List auditoriums |
| GET | `/auditoriums/{id}` | Public | Auditorium and its seats |
| GET | `/showtimes` | Public | Paginated screenings; optional `movie_id`, `date` filters |
| GET | `/showtimes/{id}` | Public | Showtime detail |
| GET | `/showtimes/{id}/seats` | Public | Current seat availability |
| POST | `/showtimes` | Admin | Create showtime |
| PUT, PATCH | `/showtimes/{id}` | Admin | Replace or update showtime |
| DELETE | `/showtimes/{id}` | Admin | Delete showtime without orders |
| POST | `/showtimes/{id}/holds` | Authenticated | Reserve one or more seats |
| GET | `/holds` | Authenticated | List own holds; admins see all |
| GET | `/holds/{id}` | Owner/admin | Hold detail |
| DELETE | `/holds/{id}` | Owner/admin | Release hold |
| POST | `/orders` | Owner/admin | Check out a hold |
| GET | `/orders` | Authenticated | List own orders; admins see all |
| GET | `/orders/{id}` | Owner/admin | Order detail |
| GET | `/orders/{id}/tickets` | Owner/admin | Tickets for an order |
| PATCH | `/orders/{id}` | Owner/admin | Cancel order |
| GET | `/users` | Admin | Paginated users |
| PATCH | `/users/{id}` | Admin | Change role |

Paginated endpoints accept `page` (default 1) and `limit` (default 20, maximum 100). They return `data`, `total`, `page`, `limit`, `next`, and `prev`.

## Demo walkthrough and example requests

Run these commands in Bash or Git Bash with the server running in a separate terminal. Start with freshly seeded development data. The example passwords are for local demonstration only.

### 1. Register and log in

```bash
B=http://127.0.0.1:5001/api/v1
J='Content-Type: application/json'
get(){ python -c "import sys,json; print(json.load(sys.stdin)['$1'])"; }
pretty(){ python -m json.tool; }

curl -s -X POST "$B/auth/register" -H "$J" -d '{"email":"alice@example.com","full_name":"Alice","password":"alice-pass-1"}' | pretty
curl -s -X POST "$B/auth/register" -H "$J" -d '{"email":"bob@example.com","full_name":"Bob","password":"bob-pass-12"}' | pretty
curl -s -X POST "$B/auth/register" -H "$J" -d '{"email":"admin@example.com","full_name":"Admin","password":"local-admin-pass-1"}' | pretty
```

Promote the local demo admin using MySQL:

```bash
mysql -h 127.0.0.1 -u ticketing -p ticketing_dev -e "UPDATE users SET role='admin' WHERE email='admin@example.com';"
```

```bash
ALICE=$(curl -s -X POST "$B/auth/login" -H "$J" -d '{"email":"alice@example.com","password":"alice-pass-1"}' | get access_token)
BOB=$(curl -s -X POST "$B/auth/login" -H "$J" -d '{"email":"bob@example.com","password":"bob-pass-12"}' | get access_token)
ADMIN=$(curl -s -X POST "$B/auth/login" -H "$J" -d '{"email":"admin@example.com","password":"local-admin-pass-1"}' | get access_token)
curl -s "$B/auth/me" -H "Authorization: Bearer $ALICE" | pretty
```

Registration returns 201. Login returns 200 with `access_token`, `token_type` and `expires_in` (3600 by default).

### 2. Browse the catalog

```bash
curl -s "$B/movies?page=1&limit=5&q=dune" | pretty
curl -s "$B/movies/1" | pretty
curl -s "$B/movies/1/showtimes" | pretty
curl -s "$B/auditoriums" | pretty
curl -s "$B/auditoriums/1" | pretty
curl -s "$B/showtimes?movie_id=1" | pretty
curl -s "$B/showtimes/1" | pretty
curl -s "$B/showtimes/1/seats" | pretty
```

These requests return HTTP 200. The seat map contains `showtime_id` and a `seats` array with each seat's ID, row, number and status (`available`, `held`, or `sold`).

### 3. Alice reserves three seats

```bash
HOLD=$(curl -s -X POST "$B/showtimes/1/holds" -H "Authorization: Bearer $ALICE" -H "$J" -d '{"seat_ids":[1,2,3]}')
echo "$HOLD" | pretty
AH=$(echo "$HOLD" | get id)
```

Expected: HTTP 201, status `active`, three seats, and one shared expiration time with `seconds_left` close to 600.

### 4. Bob attempts a conflicting reservation

```bash
curl -i -X POST "$B/showtimes/1/holds" -H "Authorization: Bearer $BOB" -H "$J" -d '{"seat_ids":[3,4,5]}'
curl -s "$B/showtimes/1/seats" | python -c "import sys,json; print([(s['row_label']+str(s['seat_number']),s['status']) for s in json.load(sys.stdin)['seats'][:6]])"
```

Expected: HTTP 409 `seat_unavailable`. Seats A1–A3 remain held by Alice; A4–A5 remain available. Bob does not receive a partial reservation.

### 5. Alice checks out

```bash
O=$(curl -s -X POST "$B/orders" -H "Authorization: Bearer $ALICE" -H "$J" -d "{\"hold_id\":$AH}")
echo "$O" | pretty
OID=$(echo "$O" | get id)
curl -s "$B/orders/$OID/tickets" -H "Authorization: Bearer $ALICE" | pretty
```

Expected: HTTP 201, total `37.50`, status `paid`, and three tickets with unique codes. With the console backend, the confirmation appears in the server terminal and `email_status` becomes `sent`. The seats now appear sold.

### 6. Verify duplicate checkout and ownership protection

```bash
curl -i -X POST "$B/orders" -H "Authorization: Bearer $ALICE" -H "$J" -d "{\"hold_id\":$AH}"
curl -i "$B/orders/$OID" -H "Authorization: Bearer $BOB"
curl -i "$B/orders/$OID" -H "Authorization: Bearer $ADMIN"
curl -s "$B/orders" -H "Authorization: Bearer $ALICE" | pretty
```

Expected: duplicate checkout returns 409 `hold_expired`; Bob receives 403; the admin receives 200.

### 7. Verify authentication and validation

```bash
curl -i -X POST "$B/movies" -H "$J" -d '{"title":"X","duration_minutes":90}'
curl -i -X POST "$B/movies" -H "$J" -H "Authorization: Bearer $ALICE" -d '{"title":"X","duration_minutes":90}'
curl -i -X POST "$B/auth/login" -H "$J" -d '{"email":"alice@example.com","password":"wrong-pass"}'
curl -i -X POST "$B/auth/login" -H "$J" -d '{"email":"nobody@example.com","password":"wrong-pass"}'
curl -i -X POST "$B/auth/register" -H "$J" -d '{"email":"ALICE@example.com","full_name":"A","password":"whatever-1"}'
curl -i -X POST "$B/showtimes/1/holds" -H "Authorization: Bearer $BOB" -H "$J" -d '{"seat_ids":[4,4]}'
curl -i -X POST "$B/showtimes/1/holds" -H "Authorization: Bearer $BOB" -H "$J" -d '{"seat_ids":[60]}'
```

Expected, in order: 401, 403, 401, 401, 409, 422, 422. Wrong-password and unknown-account login responses are identical.

### 8. Check hold expiration and release

```bash
BH=$(curl -s -X POST "$B/showtimes/1/holds" -H "Authorization: Bearer $BOB" -H "$J" -d '{"seat_ids":[4,5]}' | get id)
curl -s "$B/holds" -H "Authorization: Bearer $BOB" | pretty
curl -s "$B/holds/$BH" -H "Authorization: Bearer $BOB" | pretty
curl -i -X POST "$B/showtimes/1/holds" -H "Authorization: Bearer $BOB" -H "$J" -d '{"seat_ids":[6]}'
```

The second hold for the same user and showtime should return 409 `active_hold_exists` in this sequential scenario. To demonstrate expiration without waiting ten minutes, update the development database only:

```bash
mysql -h 127.0.0.1 -u ticketing -p ticketing_dev -e "UPDATE holds SET expires_at=UTC_TIMESTAMP() WHERE id=$BH;"
curl -s "$B/holds/$BH" -H "Authorization: Bearer $BOB" | pretty
curl -i -X POST "$B/orders" -H "Authorization: Bearer $BOB" -H "$J" -d "{\"hold_id\":$BH}"
```

Expected: status `expired`, zero seconds remaining, and checkout returns 409. Seats A4–A5 appear available again. To demonstrate release, create a fresh hold and delete it:

```bash
RH=$(curl -s -X POST "$B/showtimes/1/holds" -H "Authorization: Bearer $BOB" -H "$J" -d '{"seat_ids":[4,5]}' | get id)
curl -i -X DELETE "$B/holds/$RH" -H "Authorization: Bearer $BOB"
```

Expected: 204 No Content.

### 9. Cancel Alice's order

```bash
curl -s -X PATCH "$B/orders/$OID" -H "Authorization: Bearer $ALICE" -H "$J" -d '{"status":"cancelled"}' | pretty
curl -s "$B/showtimes/1/seats" | pretty
curl -i -X PATCH "$B/orders/$OID" -H "Authorization: Bearer $ALICE" -H "$J" -d '{"status":"cancelled"}'
```

Expected: status `cancelled`, seats A1–A3 become available, and a second cancellation returns 409 `order_already_cancelled`.

### 10. Admin movie and showtime management

```bash
M=$(curl -s -X POST "$B/movies" -H "Authorization: Bearer $ADMIN" -H "$J" -d '{"title":"Demo Day","duration_minutes":95,"rating":"PG"}')
echo "$M" | pretty
MID=$(echo "$M" | get id)
curl -s -X PATCH "$B/movies/$MID" -H "Authorization: Bearer $ADMIN" -H "$J" -d '{"rating":"PG-13"}' | pretty
curl -s -X PUT "$B/movies/$MID" -H "Authorization: Bearer $ADMIN" -H "$J" -d '{"title":"Demo Day","duration_minutes":100,"rating":"PG"}' | pretty
FUTURE=$(python -c "from datetime import datetime,timedelta,timezone; print((datetime.now(timezone.utc)+timedelta(days=7)).strftime('%Y-%m-%dT%H:%M:%SZ'))")
S=$(curl -s -X POST "$B/showtimes" -H "Authorization: Bearer $ADMIN" -H "$J" -d "{\"movie_id\":$MID,\"auditorium_id\":1,\"starts_at\":\"$FUTURE\",\"price\":\"13.00\"}")
echo "$S" | pretty
SID=$(echo "$S" | get id)
curl -s -X PATCH "$B/showtimes/$SID" -H "Authorization: Bearer $ADMIN" -H "$J" -d '{"price":"15.00"}' | pretty
curl -s -X PUT "$B/showtimes/$SID" -H "Authorization: Bearer $ADMIN" -H "$J" -d "{\"movie_id\":$MID,\"auditorium_id\":1,\"starts_at\":\"$FUTURE\",\"price\":\"14.00\"}" | pretty
curl -i -X DELETE "$B/showtimes/$SID" -H "Authorization: Bearer $ADMIN"
curl -i -X DELETE "$B/movies/$MID" -H "Authorization: Bearer $ADMIN"
```

Creates return 201, updates return 200, and successful deletes return 204.

### 11. Admin user management

```bash
curl -s "$B/users" -H "Authorization: Bearer $ADMIN" | pretty
# On freshly seeded data, Bob is user 2; verify the ID above first.
curl -s -X PATCH "$B/users/2" -H "Authorization: Bearer $ADMIN" -H "$J" -d '{"role":"admin"}' | pretty
curl -s -X PATCH "$B/users/2" -H "Authorization: Bearer $ADMIN" -H "$J" -d '{"role":"user"}' | pretty
```

Expected: 200 with the updated user record. Admins cannot change their own role.

## Error format

Errors use a consistent JSON structure. For example, a conflicting reservation returns HTTP 409:

```json
{
  "code": "seat_unavailable",
  "message": "One or more seats are already held or sold. No seats were held.",
  "details": [{"field": "seat_ids", "issue": "seat_3_unavailable"}]
}
```

| Status | Meaning |
|---|---|
| 200 | Successful request |
| 201 | Resource created |
| 204 | Successful request with no response body |
| 400 | Invalid JSON request body |
| 401 | Missing or invalid authentication |
| 403 | Insufficient permissions |
| 404 | Resource not found |
| 405 | Method not allowed |
| 409 | Conflict, duplicate reservation, or expired hold |
| 422 | Field validation failure |
| 500 | Unexpected server error |
| 503 | Database unavailable (health check) |

## Testing

| Test file | Cases | Coverage |
|---|---:|---|
| `test_auth.py` | 12 | Registration, login, JWT, roles |
| `test_catalog.py` | 13 | Movie/showtime CRUD, pagination, filtering, auditoriums |
| `test_errors.py` | 5 | Error responses and health |
| `test_holds.py` | 11 | Expiration, conflicts, ownership, concurrency |
| `test_orders.py` | 9 | Checkout, rollback, email failure, cancellation |
| **Total** | **50** | |

The concurrency test expects exactly one successful reservation and nine HTTP 409 responses when ten users compete for one seat. The checkout rollback test checks that a failure does not leave partial orders or tickets. Email failure is tested with a fake sender, not a real SMTP server.

## Scaling analysis

### Estimated load

For a hypothetical opening night, assume 1,000 users view the same showtime and refresh the seat map every five seconds. This produces about 200 seat-map requests per second. If 250 users attempt holds in the first minute and 150 complete checkout, that adds about 4.2 hold requests and 2.5 checkout requests per second. The estimated read-to-write request ratio is roughly 30:1.

With ten auditoriums, 150 seats each, six screenings per auditorium per day and 70% occupancy, the service would generate around 6,300 tickets per day (2.3 million per year). At an illustrative 100–150 bytes per ticket including indexes, ticket storage would be roughly 230–345 MB annually. Actual database size depends on row sizes, indexes and other tables.

These are workload estimates, not measured performance results. We expect repeated seat availability queries and database connections to be early bottlenecks.

### Scaling techniques

| Technique | Benefit | Trade-off | Status |
|---|---|---|---|
| Catalog HTTP caching | Reduces repeated catalog requests | Briefly stale catalog data | Implemented (60-second cache headers on movie/showtime catalog routes) |
| Database indexing | Faster reservation and expiry lookups | Storage and write overhead | Implemented; query plans should be verified |
| Short-TTL seat-map caching | Reduces repeated seat-map queries | Stale displays and cache coordination | Proposed first improvement |
| Load balancing | Distributes requests across Flask instances | More infrastructure and connections | Proposed second improvement |
| Background email | Removes SMTP latency from checkout | Queue, workers and retries | Future improvement |
| Read replicas | Distributes database reads | Replication lag and cost | Deferred |
| Sharding | Distributes storage and writes | Cross-shard complexity | Not needed at estimated scale |

The current seat map uses `Cache-Control: no-store`. A future shared cache with a 1–2 second TTL could reduce repeated reads; with coordinated refreshes, a two-second TTL could reduce 200 seat-map requests per second to about 0.5 cache refreshes per second per showtime. Reservations must still go directly to MySQL so stale cached data cannot cause double-booking.

Multiple Flask instances could share the same database and JWT signing secret without sticky sessions. Connection pooling and connection limits would need to be considered before increasing the number of instances.

## Limitations and future improvements

- No external payment processing or refunds are implemented.
- Email delivery is synchronous after checkout commits; background delivery and retries are future improvements.
- The one-active-hold-per-user check is not protected by a dedicated unique constraint. Concurrent requests by the same user may bypass that rule, although the seat-claim primary key still prevents duplicate seat claims.
- Real-time seat updates through WebSockets or server-sent events are not implemented.
- Production deployment, distributed caching, and large-scale load testing remain future work.

## Team

| Member | Role | GitHub |
|---|---|---|
| David Le | API Lead | [@DavidLe999](https://github.com/DavidLe999) |
| Ryen Arias | Database Lead | [@RyenArias](https://github.com/RyenArias) |
| Steve Dang | Security & QA Lead | [@MaWon15](https://github.com/MaWon15) |
| Brittany Chavez Avila | Documentation & Scaling Lead | [@Brittanychavezavila](https://github.com/Brittanychavezavila) |