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

## Deployment on AWS
The API is deployed and tested on an **Amazon EC2** instance.

| Item | Setup |
|---|---|
| Compute | EC2 t3.micro, Ubuntu 26.04 LTS (Free plan) |
| Region | us-east-2 (Ohio) |
| Access | SSH with a key pair; key file kept local and never committed |
| Network | Security group allows SSH and port 8000 from my own IP only (/32), not the whole internet |
| Cost control | Zero-spend budget alert; instance stopped when not in use |

**Steps**
1. Launched the EC2 instance and connected over SSH.
2. Installed Python, created a virtual environment and installed the requirements.
3. Started the API so it listens on all interfaces:
   ```bash
   uvicorn main:app --host 0.0.0.0 --port 8000
   ```
4. Opened `http://<public-ip>:8000/docs` from my laptop and ran the full ticket workflow.

### Screenshots
Public IP and a test email address are blacked out.

| | |
|---|---|
| **API documentation served from EC2** | ![API docs](screenshots/01-api-docs.png) |
| **Health check against the EC2 public IP (200 OK)** | ![Health check](screenshots/03-health-check-aws.png) |
| **Critical ticket auto-escalated on creation** | ![Escalated ticket](screenshots/02-critical-auto-escalated.png) |
| **Ticket assigned and resolved** | ![Resolved ticket](screenshots/04-resolved-ticket.png) |

## Roadmap
- Run the API as a systemd service so it restarts on reboot
- CloudWatch alarm on instance health
- Email format validation
- Work-note comments on tickets
- Average resolution time in `/stats`