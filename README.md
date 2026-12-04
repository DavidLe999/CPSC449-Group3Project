# CPSC449-Group3Project
 Team <G3>: <Steve Dang>, <David Le>, <Ryen Arias>, <Brittany>

# Overview: 
    A movie ticket service involves creating a ticket for a seat, with a single movie, and a certain timeslot. A person will be able to temporarily reserve a seat, and for all other users trying to take the seat, they will not be able to select that specific seat, such as in a seat hold. A person will be able to reserve multiple seats simultaneously, but all selected seats by that person will also expire simultaneously. Once a person has a ticket, they will be sent a copy of the ticket, through an email.

## Setup (clean machine)

1. Clone the repository
   ```bash
   git clone <repo-url> && cd <repo-folder>
   ```
2. Create and activate a virtual environment
   ```bash
   python3 -m venv venv
   source venv/bin/activate        # Windows: venv\Scripts\activate
   ```
3. Install dependencies
   ```bash
   pip install -r requirements.txt
   ```
4. Configure the environment
   ```bash
   cp .env.example .env
   ```
   Edit `.env` and set: `<DB_HOST, DB_USER, DB_PASSWORD, DB_NAME, SECRET_KEY, ...>`
5. Create and seed the database
   ```bash
   mysql -u root -p -e "CREATE DATABASE IF NOT EXISTS ticketing_dev CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci; CREATE DATABASE IF NOT EXISTS ticketing_test CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;"
   python -m scripts.init_db
   ```
6. Run the service
   ```bash
   <command>        # runs at http://localhost:<port>
   ```
7. Run the tests
   ```bash
   pytest
   ```

## Project structure
<short tree: app factory, blueprints, models, tests>

## Authentication
<how to register, log in, and send the token/session; list the roles: admin, customer>

## API endpoints
| Method | Path | Auth | Description |
|---|---|---|---|
| POST | /api/v1/auth/register | Public | Register |
| ... | ... | ... | ... |

## Example requests
<one curl command per endpoint, with a sample response>

## Error format
<show the one JSON error format used everywhere>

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
- [ ] Register and login: `.gitignore`, `.env.example`, `config.py` 
- [ ] Salted password hashing: `/app/auth.py`, `/app/errors.py`
- [ ] Roles (admin, customer) and ownership rules
- [ ] Secrets in `.env`, plus `.env.example`
- [ ] pytest suite: success, validation failure, 401/403, with a separate test configuration: 
      all files in folder: `/tests`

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
