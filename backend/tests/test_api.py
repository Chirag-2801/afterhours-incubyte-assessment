"""Acceptance tests for the booking rules. Run with: pytest -q"""
import os
import sys
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

os.environ["DATABASE_PATH"] = str(Path(__file__).parent / "test.db")
Path(os.environ["DATABASE_PATH"]).unlink(missing_ok=True)
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from app.main import app  # noqa: E402

client = TestClient(app)


@pytest.fixture(autouse=True)
def clean_bookings_and_events():
    # Seed data is created on first import; bookings from prior tests are cleared.
    from app.main import db
    with db() as conn:
        conn.execute("DELETE FROM bookings")
        conn.execute("DELETE FROM users WHERE email != 'admin@chirag.dev'")
        conn.execute("DELETE FROM events WHERE code NOT LIKE 'MUM-%'")
        conn.execute("UPDATE events SET seats=240 WHERE code='MUM-001'")


def signup(email="guest@example.com"):
    response = client.post("/api/auth/register", json={"name": "Guest User", "email": email, "password": "password123"})
    return {"Authorization": f"Bearer {response.json()['token']}"}


def admin_headers():
    response = client.post("/api/auth/login", json={"email": "admin@chirag.dev", "password": "ChiragDemo2026!"})
    return {"Authorization": f"Bearer {response.json()['token']}"}


def test_register_login_and_reject_duplicate_email():
    assert client.post("/api/auth/register", json={"name":"Test User","email":"new@example.com","password":"password123"}).status_code == 201
    assert client.post("/api/auth/register", json={"name":"Test User","email":"NEW@example.com","password":"password123"}).status_code == 409
    assert client.post("/api/auth/login", json={"email":"new@example.com","password":"password123"}).status_code == 200


def test_booking_reserves_seats_and_cancellation_restores_them():
    headers = signup()
    event = client.get("/api/events").json()[0]
    before = event["seats"]
    booking = client.post(f"/api/events/{event['id']}/book", json={"tickets": 2}, headers=headers)
    assert booking.status_code == 201
    assert booking.json()["total"] == event["price"] * 2
    assert client.get("/api/events").json()[0]["seats"] == before - 2
    assert client.post(f"/api/bookings/{booking.json()['id']}/cancel", headers=headers).json()["status"] == "cancelled"
    assert client.get("/api/events").json()[0]["seats"] == before


def test_cannot_overbook_and_seats_stay_unchanged():
    headers = signup()
    event = client.get("/api/events").json()[0]
    response = client.post(f"/api/events/{event['id']}/book", json={"tickets": event["seats"] + 1}, headers=headers)
    assert response.status_code == 409
    assert client.get("/api/events").json()[0]["seats"] == event["seats"]


def test_event_create_is_admin_only_and_event_code_is_unique():
    payload = {"code":"UNIQUE-1","name":"Test show","venue":"Test venue","category":"Theatre","starts_at":"2027-12-31T20:00:00+05:30","price":500,"seats":20}
    assert client.post("/api/events", json=payload, headers=signup()).status_code == 403
    assert client.post("/api/events", json=payload, headers=admin_headers()).status_code == 201
    payload["name"] = "Duplicate code"
    assert client.post("/api/events", json=payload, headers=admin_headers()).status_code == 409


def test_only_booking_owner_can_cancel():
    owner = signup("owner@example.com")
    stranger = signup("stranger@example.com")
    event_id = client.get("/api/events").json()[0]["id"]
    booking_id = client.post(f"/api/events/{event_id}/book", json={"tickets":1}, headers=owner).json()["id"]
    assert client.post(f"/api/bookings/{booking_id}/cancel", headers=stranger).status_code == 403


def test_cannot_cancel_twice_and_my_bookings_are_scoped_to_user():
    owner = signup("owner-again@example.com")
    other = signup("another-user@example.com")
    event_id = client.get("/api/events").json()[0]["id"]
    booking = client.post(f"/api/events/{event_id}/book", json={"tickets":1}, headers=owner).json()
    assert len(client.get("/api/bookings/me", headers=owner).json()) == 1
    assert client.get("/api/bookings/me", headers=other).json() == []
    assert client.post(f"/api/bookings/{booking['id']}/cancel", headers=owner).status_code == 200
    assert client.post(f"/api/bookings/{booking['id']}/cancel", headers=owner).status_code == 409


def test_cannot_book_past_event_or_invalid_ticket_count():
    headers = signup("past-event@example.com")
    payload = {"code":"PAST-1","name":"Past show","venue":"Test venue","category":"Theatre","starts_at":"2020-01-01T20:00:00+05:30","price":500,"seats":20}
    past = client.post("/api/events", json=payload, headers=admin_headers()).json()
    assert client.post(f"/api/events/{past['id']}/book", json={"tickets":1}, headers=headers).status_code == 409
    future_id = client.get("/api/events").json()[0]["id"]
    assert client.post(f"/api/events/{future_id}/book", json={"tickets":0}, headers=headers).status_code == 422


def test_search_date_range_includes_the_end_date():
    rows = client.get("/api/events/search", params={"date_from":"2027-01-16", "date_to":"2027-01-16"}).json()
    assert [row["code"] for row in rows] == ["MUM-001"]
