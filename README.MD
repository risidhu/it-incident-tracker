# IT Incident Tracker API

A REST API for logging, triaging and reporting on IT incidents, built with Python and FastAPI.

## Features
- Create, view, update and delete incident tickets
- Filter tickets by status, priority, category and site
- "Open tickets only" view that hides resolved incidents
- Business rule: critical incidents are automatically escalated
- Required requester email on every ticket
- `/stats` endpoint with counts by status, priority and category
- Input validation with clear error messages (422)
- Automated tests with pytest

## Tech stack
Python · FastAPI · SQLModel · SQLite · pytest · Uvicorn

## Run it locally
```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
uvicorn main:app --reload
```
Then open http://127.0.0.1:8000/docs for interactive API documentation.

## Endpoints
| Method | URL | Purpose |
|---|---|---|
| GET | `/health` | Service health check |
| POST | `/tickets` | Log a new incident |
| GET | `/tickets` | List tickets (filters: status, priority, category, site, open_only) |
| GET | `/tickets/{id}` | Get one ticket |
| PATCH | `/tickets/{id}` | Update a ticket (assign, escalate, resolve) |
| DELETE | `/tickets/{id}` | Delete a ticket |
| GET | `/stats` | Ticket counts for reporting |

## Run the tests
```bash
pytest -v
```

## Roadmap
- Email format validation
- Work-note comments on tickets
- Average resolution time in `/stats`
- Deploy to AWS (Lambda, API Gateway, DynamoDB)