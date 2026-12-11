from __future__ import annotations

import base64
import hashlib
import hmac
import json
import os
import secrets
import sqlite3
from datetime import datetime, timezone
from pathlib import Path
from typing import Optional

from fastapi import Depends, FastAPI, Header, HTTPException, Query
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field

ROOT = Path(__file__).resolve().parents[1]
DB_PATH = Path(os.getenv("DATABASE_PATH", ROOT / "events.db"))
SECRET = os.getenv("JWT_SECRET", "local-development-secret-change-me").encode()
app = FastAPI(title="Chirag's Event Ticket Booking API", version="1.0.0")
app.add_middleware(CORSMiddleware, allow_origins=["http://localhost:5173", "http://127.0.0.1:5173"], allow_credentials=True, allow_methods=["*"], allow_headers=["*"])


def db():
    conn = sqlite3.connect(DB_PATH, timeout=10)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    return conn


def now():
    return datetime.now(timezone.utc)


def iso(value: str) -> datetime:
    try:
        parsed = datetime.fromisoformat(value.replace("Z", "+00:00"))
        return parsed.replace(tzinfo=timezone.utc) if parsed.tzinfo is None else parsed
    except ValueError as exc:
        raise HTTPException(422, "Use a valid ISO 8601 date and time.") from exc


def utc_iso(value: str) -> str:
    return iso(value).astimezone(timezone.utc).isoformat()


def pw_hash(password: str, salt: Optional[bytes] = None) -> str:
    salt = salt or secrets.token_bytes(16)
    digest = hashlib.pbkdf2_hmac("sha256", password.encode(), salt, 180_000)
    return base64.urlsafe_b64encode(salt + digest).decode()


def verify_password(password: str, encoded: str) -> bool:
    raw = base64.urlsafe_b64decode(encoded.encode())
    return hmac.compare_digest(raw[16:], hashlib.pbkdf2_hmac("sha256", password.encode(), raw[:16], 180_000))


def token_for(user):
    payload = base64.urlsafe_b64encode(json.dumps({"sub": user["id"], "role": user["role"], "exp": int(now().timestamp()) + 86400}).encode()).decode().rstrip("=")
    sig = base64.urlsafe_b64encode(hmac.new(SECRET, payload.encode(), hashlib.sha256).digest()).decode().rstrip("=")
    return f"{payload}.{sig}"


def current_user(authorization: Optional[str] = Header(default=None)):
    if not authorization or not authorization.startswith("Bearer "):
        raise HTTPException(401, "Sign in to continue.")
    try:
        payload, signature = authorization[7:].split(".", 1)
        expected = base64.urlsafe_b64encode(hmac.new(SECRET, payload.encode(), hashlib.sha256).digest()).decode().rstrip("=")
        if not hmac.compare_digest(signature, expected):
            raise ValueError("signature")
        claims = json.loads(base64.urlsafe_b64decode(payload + "=" * (-len(payload) % 4)))
        if claims["exp"] < int(now().timestamp()):
            raise ValueError("expired")
        with db() as conn:
            user = conn.execute("SELECT id,name,email,role FROM users WHERE id=?", (claims["sub"],)).fetchone()
        if not user:
            raise ValueError("user")
        return dict(user)
    except Exception as exc:
        raise HTTPException(401, "Your session is invalid or expired. Please sign in again.") from exc


def admin(user=Depends(current_user)):
    if user["role"] != "admin":
        raise HTTPException(403, "Admin access is required.")
    return user


class AuthInput(BaseModel):
    name: str = Field(min_length=2, max_length=80)
    email: str = Field(min_length=5, max_length=160)
    password: str = Field(min_length=8, max_length=128)


class LoginInput(BaseModel):
    email: str
    password: str


class EventInput(BaseModel):
    code: str = Field(min_length=2, max_length=24)
    name: str = Field(min_length=2, max_length=120)
    venue: str = Field(min_length=2, max_length=120)
    category: str = Field(min_length=2, max_length=40)
    starts_at: str
    price: float = Field(ge=0)
    seats: int = Field(ge=0)
    description: str = Field(default="", max_length=1000)
    image: str = Field(default="", max_length=400)


class BookingInput(BaseModel):
    tickets: int = Field(ge=1)


class SeatsInput(BaseModel):
    seats: int = Field(ge=1)


def init_db():
    with db() as conn:
        conn.executescript("""
        CREATE TABLE IF NOT EXISTS users(id INTEGER PRIMARY KEY, name TEXT NOT NULL, email TEXT NOT NULL UNIQUE COLLATE NOCASE, password_hash TEXT NOT NULL, role TEXT NOT NULL DEFAULT 'user');
        CREATE TABLE IF NOT EXISTS events(id INTEGER PRIMARY KEY, code TEXT NOT NULL UNIQUE COLLATE NOCASE, name TEXT NOT NULL, venue TEXT NOT NULL, category TEXT NOT NULL, starts_at TEXT NOT NULL, price REAL NOT NULL CHECK(price>=0), seats INTEGER NOT NULL CHECK(seats>=0), description TEXT NOT NULL DEFAULT '', image TEXT NOT NULL DEFAULT '');
        CREATE TABLE IF NOT EXISTS bookings(id INTEGER PRIMARY KEY, user_id INTEGER NOT NULL REFERENCES users(id), event_id INTEGER NOT NULL REFERENCES events(id), tickets INTEGER NOT NULL CHECK(tickets>0), total REAL NOT NULL, booked_at TEXT NOT NULL, status TEXT NOT NULL CHECK(status IN ('confirmed','cancelled')));
        CREATE INDEX IF NOT EXISTS idx_events_starts ON events(starts_at);
        CREATE INDEX IF NOT EXISTS idx_bookings_user ON bookings(user_id, booked_at);
        """)
        conn.execute("INSERT OR IGNORE INTO users(name,email,password_hash,role) VALUES(?,?,?,?)", ("Chirag Kriplani", "admin@chirag.dev", pw_hash("ChiragDemo2026!"), "admin"))
        count = conn.execute("SELECT COUNT(*) FROM events").fetchone()[0]
        if count == 0:
            samples = [
                ("MUM-001", "Afterglow: Live in Mumbai", "Jio World Garden, Mumbai", "Concert", "2027-01-16T19:30:00+05:30", 2499, 240, "An open-air night of indie favourites, warm lights and great company.", ""),
                ("MUM-002", "The Future of Design", "NCPA, Mumbai", "Conference", "2027-01-24T10:00:00+05:30", 1499, 180, "A day of thoughtful talks and practical ideas from people shaping what comes next.", ""),
                ("MUM-003", "Mumbai City FC vs Bengaluru FC", "Mumbai Football Arena", "Sports", "2027-02-08T20:00:00+05:30", 799, 560, "Feel every moment from the stands at a big night of Indian Super League football.", ""),
                ("MUM-004", "A Thousand Words", "Prithvi Theatre, Mumbai", "Theatre", "2027-02-14T19:00:00+05:30", 650, 92, "A tender, funny new play about the things we never quite get around to saying.", ""),
            ]
            samples = [(*row[:4], utc_iso(row[4]), *row[5:]) for row in samples]
            conn.executemany("INSERT INTO events(code,name,venue,category,starts_at,price,seats,description,image) VALUES(?,?,?,?,?,?,?,?,?)", samples)
        # Keep timestamp strings in one timezone so SQLite's indexed text comparisons are chronological.
        for row in conn.execute("SELECT id,starts_at FROM events").fetchall():
            normalized = utc_iso(row["starts_at"])
            if normalized != row["starts_at"]:
                conn.execute("UPDATE events SET starts_at=? WHERE id=?", (normalized, row["id"]))


init_db()


@app.get("/api/health")
def health():
    return {"status": "ok"}


@app.post("/api/auth/register", status_code=201)
def register(data: AuthInput):
    email = data.email.strip().lower()
    if "@" not in email:
        raise HTTPException(422, "Enter a valid email address.")
    try:
        with db() as conn:
            cur = conn.execute("INSERT INTO users(name,email,password_hash) VALUES(?,?,?)", (data.name.strip(), email, pw_hash(data.password)))
            user = conn.execute("SELECT id,name,email,role FROM users WHERE id=?", (cur.lastrowid,)).fetchone()
        return {"token": token_for(user), "user": dict(user)}
    except sqlite3.IntegrityError as exc:
        raise HTTPException(409, "An account with this email already exists.") from exc


@app.post("/api/auth/login")
def login(data: LoginInput):
    with db() as conn:
        user = conn.execute("SELECT * FROM users WHERE email=? COLLATE NOCASE", (data.email.strip(),)).fetchone()
    if not user or not verify_password(data.password, user["password_hash"]):
        raise HTTPException(401, "Email or password is incorrect.")
    safe_user = {k: user[k] for k in ("id", "name", "email", "role")}
    return {"token": token_for(safe_user), "user": safe_user}


def event_row(row):
    return {**dict(row), "starts_at": row["starts_at"]}


@app.get("/api/events")
def list_events():
    with db() as conn:
        rows = conn.execute("SELECT * FROM events WHERE starts_at>? ORDER BY starts_at", (now().isoformat(),)).fetchall()
    return [event_row(row) for row in rows]


@app.get("/api/events/search")
def search_events(q: str = "", category: str = "", venue: str = "", date_from: str = "", date_to: str = "", min_price: Optional[float] = Query(default=None, ge=0), max_price: Optional[float] = Query(default=None, ge=0)):
    sql = "SELECT * FROM events WHERE starts_at>?"
    args: list = [now().isoformat()]
    if q:
        sql += " AND (name LIKE ? OR venue LIKE ? OR category LIKE ? OR code LIKE ?)"
        args.extend([f"%{q}%"] * 4)
    if category:
        sql += " AND category=? COLLATE NOCASE"; args.append(category)
    if venue:
        sql += " AND venue LIKE ?"; args.append(f"%{venue}%")
    if date_from:
        sql += " AND starts_at>=?"; args.append(utc_iso(date_from if "T" in date_from else f"{date_from}T00:00:00+00:00"))
    if date_to:
        end = date_to if "T" in date_to else f"{date_to}T23:59:59.999999+00:00"
        sql += " AND starts_at<=?"; args.append(utc_iso(end))
    if min_price is not None:
        sql += " AND price>=?"; args.append(min_price)
    if max_price is not None:
        sql += " AND price<=?"; args.append(max_price)
    sql += " ORDER BY starts_at"
    with db() as conn:
        return [event_row(row) for row in conn.execute(sql, args).fetchall()]


@app.post("/api/events", status_code=201)
def create_event(data: EventInput, user=Depends(admin)):
    iso(data.starts_at)
    try:
        with db() as conn:
            cur = conn.execute("INSERT INTO events(code,name,venue,category,starts_at,price,seats,description,image) VALUES(?,?,?,?,?,?,?,?,?)", (data.code.strip(), data.name.strip(), data.venue.strip(), data.category.strip(), utc_iso(data.starts_at), data.price, data.seats, data.description.strip(), data.image.strip()))
            row = conn.execute("SELECT * FROM events WHERE id=?", (cur.lastrowid,)).fetchone()
        return event_row(row)
    except sqlite3.IntegrityError as exc:
        raise HTTPException(409, "That event code is already in use.") from exc


@app.put("/api/events/{event_id}")
def update_event(event_id: int, data: EventInput, user=Depends(admin)):
    iso(data.starts_at)
    try:
        with db() as conn:
            cur = conn.execute("UPDATE events SET code=?,name=?,venue=?,category=?,starts_at=?,price=?,seats=?,description=?,image=? WHERE id=?", (data.code.strip(), data.name.strip(), data.venue.strip(), data.category.strip(), utc_iso(data.starts_at), data.price, data.seats, data.description.strip(), data.image.strip(), event_id))
            if not cur.rowcount: raise HTTPException(404, "Event not found.")
            row = conn.execute("SELECT * FROM events WHERE id=?", (event_id,)).fetchone()
        return event_row(row)
    except sqlite3.IntegrityError as exc:
        raise HTTPException(409, "That event code is already in use.") from exc


@app.delete("/api/events/{event_id}", status_code=204)
def delete_event(event_id: int, user=Depends(admin)):
    with db() as conn:
        cur = conn.execute("DELETE FROM events WHERE id=? AND NOT EXISTS(SELECT 1 FROM bookings WHERE bookings.event_id=events.id)", (event_id,))
        if cur.rowcount == 0:
            exists = conn.execute("SELECT id FROM events WHERE id=?", (event_id,)).fetchone()
            if not exists: raise HTTPException(404, "Event not found.")
            raise HTTPException(409, "Events with booking history cannot be deleted.")


@app.post("/api/events/{event_id}/add-seats")
def add_seats(event_id: int, data: SeatsInput, user=Depends(admin)):
    with db() as conn:
        cur = conn.execute("UPDATE events SET seats=seats+? WHERE id=?", (data.seats, event_id))
        if not cur.rowcount: raise HTTPException(404, "Event not found.")
        return event_row(conn.execute("SELECT * FROM events WHERE id=?", (event_id,)).fetchone())


@app.post("/api/events/{event_id}/book", status_code=201)
def book(event_id: int, data: BookingInput, user=Depends(current_user)):
    with db() as conn:
        conn.execute("BEGIN IMMEDIATE")
        event = conn.execute("SELECT * FROM events WHERE id=?", (event_id,)).fetchone()
        if not event: raise HTTPException(404, "Event not found.")
        if iso(event["starts_at"]) <= now(): raise HTTPException(409, "This event has already started.")
        if data.tickets > event["seats"]: raise HTTPException(409, f"Only {event['seats']} seats are available.")
        conn.execute("UPDATE events SET seats=seats-? WHERE id=?", (data.tickets, event_id))
        cur = conn.execute("INSERT INTO bookings(user_id,event_id,tickets,total,booked_at,status) VALUES(?,?,?,?,?, 'confirmed')", (user["id"], event_id, data.tickets, event["price"] * data.tickets, now().isoformat()))
        booking = conn.execute("SELECT b.*,e.name AS event_name,e.venue,e.starts_at,e.category FROM bookings b JOIN events e ON e.id=b.event_id WHERE b.id=?", (cur.lastrowid,)).fetchone()
    return dict(booking)


@app.get("/api/bookings/me")
def my_bookings(user=Depends(current_user)):
    with db() as conn:
        rows = conn.execute("SELECT b.*,e.name AS event_name,e.venue,e.starts_at,e.category FROM bookings b JOIN events e ON e.id=b.event_id WHERE b.user_id=? ORDER BY b.booked_at DESC", (user["id"],)).fetchall()
    return [dict(row) for row in rows]


@app.post("/api/bookings/{booking_id}/cancel")
def cancel_booking(booking_id: int, user=Depends(current_user)):
    with db() as conn:
        conn.execute("BEGIN IMMEDIATE")
        booking = conn.execute("SELECT b.*,e.starts_at FROM bookings b JOIN events e ON e.id=b.event_id WHERE b.id=?", (booking_id,)).fetchone()
        if not booking: raise HTTPException(404, "Booking not found.")
        if booking["user_id"] != user["id"]: raise HTTPException(403, "You can only cancel your own bookings.")
        if booking["status"] == "cancelled": raise HTTPException(409, "This booking has already been cancelled.")
        if iso(booking["starts_at"]) <= now(): raise HTTPException(409, "Bookings cannot be cancelled after an event starts.")
        conn.execute("UPDATE bookings SET status='cancelled' WHERE id=?", (booking_id,))
        conn.execute("UPDATE events SET seats=seats+? WHERE id=?", (booking["tickets"], booking["event_id"]))
        updated = conn.execute("SELECT b.*,e.name AS event_name,e.venue,e.starts_at,e.category FROM bookings b JOIN events e ON e.id=b.event_id WHERE b.id=?", (booking_id,)).fetchone()
    return dict(updated)
