"""
Automated tests. Run with:  pytest -v
Each test calls the API the same way a real client would.
"""
import os

os.environ.setdefault("PYTHONDONTWRITEBYTECODE", "1")

from fastapi.testclient import TestClient
from sqlmodel import SQLModel

import main

SQLModel.metadata.drop_all(main.engine)
main.init_db()
client = TestClient(main.app)


def new_ticket(**overrides):
    body = {"title": "Printer offline", "category": "print", "priority": "high", "site": "VAN-01", "requester_email": "teacher@school.ca"}
    body.update(overrides)
    return client.post("/tickets", json=body)


def test_health():
    assert client.get("/health").json() == {"status": "ok"}


def test_create_and_get_ticket():
    r = new_ticket()
    assert r.status_code == 201
    ticket = r.json()
    assert ticket["status"] == "new"
    assert client.get(f"/tickets/{ticket['id']}").json()["title"] == "Printer offline"


def test_bad_input_is_rejected():
    r = client.post("/tickets", json={"title": "x", "category": "coffee", "site": "VAN-01"})
    assert r.status_code == 422  # validation error


def test_missing_ticket_returns_404():
    assert client.get("/tickets/99999").status_code == 404


def test_filter_by_status():
    new_ticket(title="Wi-Fi down on floor 3", category="network", priority="critical")
    r = client.get("/tickets", params={"category": "network"})
    assert all(t["category"] == "network" for t in r.json())


def test_update_and_resolve():
    tid = new_ticket(title="Projector not displaying", category="av").json()["id"]
    r = client.patch(f"/tickets/{tid}", json={"status": "resolved", "assigned_to": "ricky"})
    body = r.json()
    assert body["status"] == "resolved"
    assert body["resolved_at"] is not None


def test_stats():
    s = client.get("/stats").json()
    assert s["total"] >= 1
    assert "by_category" in s


def test_delete():
    tid = new_ticket(title="Duplicate ticket").json()["id"]
    assert client.delete(f"/tickets/{tid}").status_code == 204
    assert client.get(f"/tickets/{tid}").status_code == 404

def test_critical_auto_escalates():
    r = new_ticket(priority = "critical")
    assert r.json() ["status"] == "escalated"

def test_open_only_hides_resolved():
    tid = new_ticket (title="Old issue").json()["id"]
    client.patch (f"/tickets/{tid}", json={"status": "resolved"})
    r = client.get("/tickets", params = {"open_only" : True})
    ids = [t["id"] for t in r.json()]
    assert tid not in ids
