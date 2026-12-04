"""
IT Incident Tracker - a small REST API (web service) built with FastAPI + SQLite.

Run it:   uvicorn main:app --reload
Docs:     http://127.0.0.1:8000/docs   (interactive - try every endpoint here)
"""
from contextlib import asynccontextmanager
from datetime import datetime, timezone
from enum import Enum
from typing import Optional

from fastapi import FastAPI, HTTPException, Query
from sqlmodel import Field, Session, SQLModel, create_engine, select


# ---------- 1. Allowed values (like dropdowns in a ticketing system) ----------
class Status(str, Enum):
    new = "new"
    in_progress = "in_progress"
    escalated = "escalated"
    resolved = "resolved"


class Priority(str, Enum):
    low = "low"
    medium = "medium"
    high = "high"
    critical = "critical"


class Category(str, Enum):
    network = "network"
    print = "print"
    av = "av"
    endpoint = "endpoint"
    account = "account"


# ---------- 2. Data models ----------
# What a client SENDS to create a ticket
class TicketCreate(SQLModel):
    title: str = Field(min_length=3, max_length=120)
    description: str = ""
    category: Category
    priority: Priority = Priority.medium
    site: str = Field(min_length=1, description="Office or building, e.g. 'VAN-01'")
    requester_email: str = Field(min_length=5, description= "Who reported the issue")


# What a client SENDS to update a ticket (every field optional)
class TicketUpdate(SQLModel):
    title: Optional[str] = None
    description: Optional[str] = None
    priority: Optional[Priority] = None
    status: Optional[Status] = None
    assigned_to: Optional[str] = None


# The database table (also what the API RETURNS)
class Ticket(TicketCreate, table=True):
    id: Optional[int] = Field(default=None, primary_key=True)
    status: Status = Status.new
    assigned_to: Optional[str] = None
    created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
    updated_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
    resolved_at: Optional[datetime] = None


# ---------- 3. Database setup ----------
engine = create_engine("sqlite:///tickets.db", connect_args={"check_same_thread": False})


def init_db() -> None:
    SQLModel.metadata.create_all(engine)


@asynccontextmanager
async def lifespan(app: FastAPI):
    init_db()  # create the table when the app starts
    yield


app = FastAPI(
    title="IT Incident Tracker",
    description="A small REST API for logging and triaging IT incidents.",
    version="1.0",
    lifespan=lifespan,
)


# ---------- 4. Endpoints (the web service) ----------
@app.get("/health")
def health():
    """Simple check that the service is up (monitoring tools call endpoints like this)."""
    return {"status": "ok"}


@app.post("/tickets", response_model=Ticket, status_code=201)
def create_ticket(ticket: TicketCreate):
    """Log a new incident. Returns 201 Created."""
    with Session(engine) as session:
        db_ticket = Ticket.model_validate(ticket)
        if db_ticket.priority == Priority.critical:
            db_ticket.status = Status.escalated
        session.add(db_ticket)
        session.commit()
        session.refresh(db_ticket)
        return db_ticket


@app.get("/tickets", response_model=list[Ticket])
def list_tickets(
    status: Optional[Status] = None,
    priority: Optional[Priority] = None,
    category: Optional[Category] = None,
    site: Optional[str] = None,
    open_only: bool = False,
    limit: int = Query(default=50, le=200),
):
    """List tickets, optionally filtered, e.g. /tickets?status=new&priority=high"""
    with Session(engine) as session:
        query = select(Ticket)
        if status:
            query = query.where(Ticket.status == status)
        if priority:
            query = query.where(Ticket.priority == priority)
        if category:
            query = query.where(Ticket.category == category)
        if site:
            query = query.where(Ticket.site == site)
        if open_only:
            query = query.where(Ticket.status != Status.resolved)
        return session.exec(query.order_by(Ticket.created_at.desc()).limit(limit)).all()


@app.get("/tickets/{ticket_id}", response_model=Ticket)
def get_ticket(ticket_id: int):
    """Get one ticket. Returns 404 if it doesn't exist."""
    with Session(engine) as session:
        ticket = session.get(Ticket, ticket_id)
        if not ticket:
            raise HTTPException(status_code=404, detail="Ticket not found")
        return ticket


@app.patch("/tickets/{ticket_id}", response_model=Ticket)
def update_ticket(ticket_id: int, changes: TicketUpdate):
    """Update only the fields you send (e.g. assign, escalate, resolve)."""
    with Session(engine) as session:
        ticket = session.get(Ticket, ticket_id)
        if not ticket:
            raise HTTPException(status_code=404, detail="Ticket not found")
        data = changes.model_dump(exclude_unset=True)
        for field, value in data.items():
            setattr(ticket, field, value)
        now = datetime.now(timezone.utc)
        ticket.updated_at = now
        if data.get("status") == Status.resolved:
            ticket.resolved_at = now
        session.add(ticket)
        session.commit()
        session.refresh(ticket)
        return ticket


@app.delete("/tickets/{ticket_id}", status_code=204)
def delete_ticket(ticket_id: int):
    """Delete a ticket. Returns 204 No Content."""
    with Session(engine) as session:
        ticket = session.get(Ticket, ticket_id)
        if not ticket:
            raise HTTPException(status_code=404, detail="Ticket not found")
        session.delete(ticket)
        session.commit()


@app.get("/stats")
def stats():
    """Counts by status, priority and category - the data behind a dashboard."""
    with Session(engine) as session:
        tickets = session.exec(select(Ticket)).all()

    def count_by(attr):
        counts = {}
        for t in tickets:
            key = getattr(t, attr).value
            counts[key] = counts.get(key, 0) + 1
        return counts

    open_tickets = [t for t in tickets if t.status != Status.resolved]
    return {
        "total": len(tickets),
        "open": len(open_tickets),
        "by_status": count_by("status"),
        "by_priority": count_by("priority"),
        "by_category": count_by("category"),
    }
