from datetime import date

from fastapi.testclient import TestClient

import main
from main import app, compute_streak

client = TestClient(app)


def test_create_and_list_habit():
    r = client.post("/habits", json={"name": "Read 20 minutes"})
    assert r.status_code == 200
    hid = r.json()["id"]
    r2 = client.get("/habits")
    assert r2.status_code == 200
    assert any(h["id"] == hid for h in r2.json())


def test_checkin_flow():
    hid = client.post("/habits", json={"name": "Stretch"}).json()["id"]
    r = client.post(f"/habits/{hid}/checkin", json={"day": "2026-09-22"})
    assert r.status_code == 200
    r2 = client.get(f"/habits/{hid}/checkins")
    assert r2.json() == ["2026-09-22"]


def test_checkin_unknown_habit_404():
    r = client.post("/habits/99999/checkin", json={"day": "2026-09-22"})
    assert r.status_code == 404


def _habit_with_days(name, days):
    hid = client.post("/habits", json={"name": name}).json()["id"]
    for d in days:
        client.post(f"/habits/{hid}/checkin", json={"day": d})
    return hid


def test_compute_streak_consecutive_run():
    days = ["2026-09-20", "2026-09-21", "2026-09-22"]
    assert compute_streak(days, date(2026, 9, 22)) == 3


def test_compute_streak_gap_breaks_run():
    days = ["2026-09-19", "2026-09-21", "2026-09-22"]
    assert compute_streak(days, date(2026, 9, 22)) == 2


def test_compute_streak_zero_when_today_missing():
    assert compute_streak(["2026-09-20", "2026-09-21"], date(2026, 9, 22)) == 0


def test_compute_streak_ignores_duplicates_and_garbage():
    days = ["2026-09-22", "2026-09-22", "not-a-date", "2026-09-21"]
    assert compute_streak(days, date(2026, 9, 22)) == 2


def test_compute_streak_empty():
    assert compute_streak([], date(2026, 9, 22)) == 0


def test_streak_endpoint(monkeypatch):
    monkeypatch.setattr(main, "today", lambda: date(2026, 9, 22))
    hid = _habit_with_days("Streak habit", ["2026-09-21", "2026-09-22", "2026-09-22"])
    r = client.get(f"/habits/{hid}/streak")
    assert r.status_code == 200
    assert r.json() == {"habit_id": hid, "streak": 2}


def test_streak_unknown_habit_404():
    assert client.get("/habits/99999/streak").status_code == 404
