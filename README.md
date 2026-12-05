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
6. Terminal 1 - Server
   source venv/bin/activate
   python -m scripts.init_db          # clear DB dev + sample data
   flask --app run run --port 5001

7. Terminal 2 - API call, while Server keep running
   Create admin: 
   ```bash
   curl -s -X POST http://127.0.0.1:5001/api/v1/auth/register -H 'Content-Type: application/json' -d "{\"email\":\"admin@example.com\",\"full_name\":\"Admin\",\"password\":\"$(grep '^SEED_ADMIN_PASSWORD=' .env | cut -d= -f2-)\"}"
   ```
   ```bash
   mysql -h 127.0.0.1 -u ticketing -p ticketing_dev -e "UPDATE users SET role='admin' WHERE email='admin@example.com';"
   ```

   Create 2 user Alice and Bob
   ```bash
   source venv/bin/activate
   B=http://127.0.0.1:5001/api/v1
   J='Content-Type: application/json'
   get(){ python -c "import sys,json;print(json.load(sys.stdin)['$1'])"; }
   pretty(){ python -m json.tool; }
   ADMIN_PW=$(grep '^SEED_ADMIN_PASSWORD=' .env | cut -d= -f2-)

   curl -s -o /dev/null -X POST $B/auth/register -H "$J" -d '{"email":"alice@example.com","full_name":"Alice","password":"alice-pass-1"}'
   curl -s -o /dev/null -X POST $B/auth/register -H "$J" -d '{"email":"bob@example.com","full_name":"Bob","password":"bob-pass-12"}'
   ALICE=$(curl -s -X POST $B/auth/login -H "$J" -d '{"email":"alice@example.com","password":"alice-pass-1"}' | get access_token)
   BOB=$(curl -s -X POST $B/auth/login -H "$J" -d '{"email":"bob@example.com","password":"bob-pass-12"}' | get access_token)
   ADMIN=$(curl -s -X POST $B/auth/login -H "$J" -d "{\"email\":\"admin@example.com\",\"password\":\"$ADMIN_PW\"}" | get access_token)
   echo "tokens ready: ${#ALICE} ${#BOB} ${#ADMIN}"
   ```

8. Health Check - Proved API and MySQL is alive
   curl -s $B/health

   Expected: {"status":"ok","database":"up"}

9. Alice hols sear A1, A2, A3 at same time
   HOLD=$(curl -s -X POST $B/showtimes/1/holds -H "Authorization: Bearer $ALICE" -H "$J" -d '{"seat_ids":[1,2,3]}'); echo $HOLD | pretty; AH=$(echo $HOLD | get id)

   Expected:  `201`, `"status": "active"`, `"seconds_left": 600`, only 1 expires_at for 3 seats

10. Bob wants A3, A4, A4. But A3 is hold by Alice
   ```curl -s -X POST $B/showtimes/1/holds -H "Authorization: Bearer $BOB" -H "$J" -d '{"seat_ids":[3,4,5]}' | pretty```
   Expected: {"code": "seat_unavailable", "message": "One or more seats are already held or sold. No seats weheld.",
       "details": [{"field": "seat_ids", "issue": "seat_3_unavailable"}]}

11. A4, A5 still avalable, this show that Bob still does not hold any seat
   curl -s $B/showtimes/1/seats | python -c "import sys,json;print([(s['row_label']+str(s['seat_number']),s['status']) for s in json.load(sys.stdin)['seats'][:6]])"
   Expected: [('A1', 'held'), ('A2', 'held'), ('A3', 'held'), ('A4', 'available'), ('A5', 'available'), ('A6', 'available')]

12. Alice buy ticket
   O=$(curl -s -X POST $B/orders -H "Authorization: Bearer $ALICE" -H "$J" -d "{\"hold_id\":$AH}"); echo $O | pretty; OID=$(echo $O | get id)
   Expected: `201`, `"total": "37.50"` (3 × 12.50), `"email_status": "sent"`, 3 tickets, each one has separate code.
   In Server Terminal: 
      --- e-mail to alice@example.com: Your tickets for The Last Projector
         Order #1: The Last Projector at ... 19:00 UTC
           Seat A1  code D5B21D669089
           Seat A2  code F9D0FE47871C
           Seat A3  code 04D5DB4CD5D8
         Total: 37.50
   Run again Case 9 will show seat A1-A3 is sold

13. Cannot Buy twice
   curl -s -X POST $B/orders -H "Authorization: Bearer $ALICE" -H "$J" -d "{\"hold_id\":$AH}"
   Expected: `409 hold_expired`: "This hold has expired, was released, or was already bought."


14. Authentication - Authorization - No Token -> 401; user often call route admin -> 403
   curl -s -X POST $B/movies -H "$J" -d '{"title":"X","duration_minutes":90}'
   curl -s -X POST $B/movies -H "Authorization: Bearer $ALICE" -H "$J" -d '{"title":"X","duration_minutes":90}'
   Expected: {"code":"authentication_required","message":"Send the header 'Authorization: Bearer <token>'.","details":[]}
            {"code":"forbidden","message":"You do not have permission to perform this action.","details":[]}

15. Admin can add a movie
   curl -s -X POST $B/movies -H "Authorization: Bearer $ADMIN" -H "$J" -d '{"title":"Demo Day","duration_minutes":95,"rating":"PG"}'

16. Bob want so see Alice order -> 403
   curl -s $B/orders/$OID -H "Authorization: Bearer $BOB"
  Expected: 403 (forbidden). But Admin same command with `$ADMIN` instead `$BOB` -> `200`.

17. Wrong password and unknown eamil will give the same result -> 401
   curl -s -X POST $B/auth/login -H "$J" -d '{"email":"alice@example.com","password":"wrong-pass"}'
   curl -s -X POST $B/auth/login -H "$J" -d '{"email":"nobody@example.com","password":"wrong-pass"}'

18. Register multiple email -> 409
   curl -s -X POST $B/auth/register -H "$J" -d '{"email":"ALICE@example.com","full_name":"A","password":"whatever-1"}'

19. Duplicate, or not belonging seat to the reference collection → 422
   curl -s -X POST $B/showtimes/1/holds -H "Authorization: Bearer $BOB" -H "$J" -d '{"seat_ids":[4,4]}'
   curl -s -X POST $B/showtimes/1/holds -H "Authorization: Bearer $BOB" -H "$J" -d '{"seat_ids":[60]}'
   Expected: `duplicates_not_allowed`, then `seat_60_not_in_this_auditorium` (seat 60th belongs Hall B, movie screent 1 in Hall A).

20. Each user just hold which active in each movie screening -> 409, prevent hold a lot of seats
   curl -s -X POST $B/showtimes/3/holds -H "Authorization: Bearer $BOB" -H "$J" -d '{"seat_ids":[64]}' > /dev/null
   curl -i -X POST $B/showtimes/3/holds -H "Authorization: Bearer $BOB" -H "$J" -d '{"seat_ids":[65]}'

21. Holding seat expire, Seat is available when expires -> 409
   BH=$(curl -s -X POST $B/showtimes/1/holds -H "Authorization: Bearer $BOB" -H "$J" -d '{"seat_ids":[4,5]}' | get id); echo "Bob hold $BH"
   mysql -u ticketing -p ticketing_dev -e "UPDATE holds SET expires_at = NOW() WHERE id = $BH"
   curl -s $B/holds/$BH -H "Authorization: Bearer $BOB" | python -c "import sys,json;d=json.load(sys.stdin);print(d  ['status'], d['seconds_left'])"
   curl -s -X POST $B/orders -H "Authorization: Bearer $BOB" -H "$J" -d "{\"hold_id\":$BH}"
   Expected: `expired 0`, 409 `hold_expires`, A4 & A5 is available

22. Cancel Order, Alice cancel order -> A1-A3 available
   curl -s -X PATCH $B/orders/$OID -H "Authorization: Bearer $ALICE" -H "$J" -d '{"status":"cancelled"}' | python -c "import sys,json;print(json.load(sys.stdin)['status'])"
   Expect: cancelled, run again Case 11. If cancle in second -> `409 order_already_cancelled`

23. 10 people hold 1 seat -> 1 win, 9 get 409
   python -m pytest -k race -v

24. Run all Tests (50/50)
   python -m pytest -q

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
