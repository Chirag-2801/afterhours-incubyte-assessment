# Afterhours — Event Ticket Booking

A full stack event discovery and ticket booking app built for the Incubyte Event Ticket Booking assessment. The product is personalized for **Chirag Kriplani**: a warm, editorial way to find a good night out, with a React and Tailwind frontend and a FastAPI backend backed by SQLite.

## Features

- Register and sign in with signed bearer tokens and salted password hashes.
- Browse upcoming Mumbai events and search by event name, code, venue, or category.
- Filter by category, browse seat availability, and book one or more tickets.
- View booking history and cancel a confirmed booking before the event starts.
- Admin event creation, editing, deletion, and seat additions.
- SQLite storage for users, events, and bookings. Successful bookings reserve seats within a database transaction and preserve the ticket price at booking time.
- Responsive React single page app styled with Tailwind CSS and custom CSS.

## Tech

- Frontend: React 18, Vite, Tailwind CSS, Lucide icons
- Backend: Python 3, FastAPI, SQLite
- Backend checks: pytest and FastAPI TestClient

## Run locally

Requirements: Python 3.9+, Node.js 20+ and npm.

### 1. Start the API

```bash
cd backend
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
uvicorn app.main:app --reload
```

The API runs at `http://localhost:8000`; interactive API docs are at `http://localhost:8000/docs`. On first run, SQLite creates `backend/events.db` and seeds sample events plus a local admin account:

- Email: `admin@chirag.dev`
- Password: set a local demo password before running the app.

This is a demo credential for local development. Change it before any public deployment. Set `JWT_SECRET` and optionally `DATABASE_PATH` in the environment for deployment or isolated test databases.

### 2. Start the frontend

In another terminal, from the repository root:

```bash
npm install
npm run dev
```

Open the Vite URL (usually `http://localhost:5173`). Set `VITE_API_URL` if the API is hosted somewhere other than `http://localhost:8000/api`.

## API routes

| Method | Route | Access | Purpose |
| --- | --- | --- | --- |
| POST | `/api/auth/register` | Public | Create an account |
| POST | `/api/auth/login` | Public | Sign in |
| GET | `/api/events` | Public | List upcoming events |
| GET | `/api/events/search` | Public | Search and filter events |
| POST | `/api/events` | Admin | Add an event |
| PUT | `/api/events/{id}` | Admin | Edit an event |
| DELETE | `/api/events/{id}` | Admin | Delete an event without booking history |
| POST | `/api/events/{id}/book` | Signed in | Reserve tickets |
| POST | `/api/events/{id}/add-seats` | Admin | Increase seat inventory |
| GET | `/api/bookings/me` | Signed in | List your bookings |
| POST | `/api/bookings/{id}/cancel` | Booking owner | Cancel before event start |

Search accepts `q`, `category`, `venue`, `date_from`, `date_to`, `min_price`, and `max_price` query parameters.

## Run the tests

```bash
cd backend
pytest -q
```

The acceptance tests cover registration and duplicate accounts, admin-only event creation and unique codes, booking totals and inventory, overbooking rejection, cancellation inventory restoration, and booking ownership. Record the real output from your run in the submission test report; do not claim a pass until you have run it.

Latest local check: **8 passed** (`pytest -q`). `npm run build` completed successfully, and `npm audit` reported **0 vulnerabilities** on 11 Dec 2026. See [`TEST_REPORT.md`](TEST_REPORT.md) for the captured output summary.

## Git workflow

The assessment expects a new repository, frequent descriptive commits, and a visible red/green/refactor development story. A fresh repository and bundle are included with this project. The initial snapshot was created with AI assistance and is transparently attributed; it does not demonstrate the earlier red/green/refactor sequence. Continue the work with small, descriptive commits as you review and extend the app. Add the AI co-author trailer to every commit where AI assistance was used. Do not present the snapshot history as evidence of a TDD process.

## My AI Usage

I used **OpenAI Codex** as an AI coding assistant during this assessment. I asked it to help choose a practical stack, scaffold the initial app, implement API and UI flows, write acceptance tests, and draft the setup documentation. I reviewed the generated code and should run it, inspect the test results, make changes I understand, and be prepared to explain the tradeoffs in an interview. AI sped up the initial structure and surfaced edge cases, while I remain responsible for correctness, security, and the final submission.

The Codex record is in [`prompts/Codex-session.json`](prompts/Codex-session.json). It includes the available conversation messages and tool-call/output records retrieved from this thread. Passwords found in the log are redacted, and private internal reasoning is omitted. No other AI tool was used on this assessment.

## Screenshots

Captured screenshots of the running app:

![Event discovery](screenshots/discovery.png)

![Ticket booking dialog](screenshots/booking.png)

![My Tickets](screenshots/my-tickets.png)

## Submission checklist

See [`SUBMISSION_CHECKLIST.md`](SUBMISSION_CHECKLIST.md) for a requirement-by-requirement status and hand-in notes.


- [x] Create a fresh Git bundle after committing the current work.
- [x] Record the AI-assisted baseline and a real test-first regression/fix cycle with AI co-author trailers.
- [x] Run the API tests and include the actual test report.
- [x] Capture screenshots of the running application.
- [x] Include the visible Codex conversation in `prompts/`; check whether your submission requires tool-call outputs too.
- [ ] Change the demo admin password and JWT secret before deploying.
