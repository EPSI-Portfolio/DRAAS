# DRAAS Backend

Backend API for the DRAAS (Disaster Recovery as a Service) platform. Built with FastAPI, PostgreSQL, and MinIO.

## Architecture

```
Agent (on client machine)
    │
    ▼
FastAPI API  ──►  MinIO (file storage)
    │
    ▼
PostgreSQL (metadata)
```

- **FastAPI** orchestrates requests — it does not store files itself
- **PostgreSQL** stores metadata: users, machines, backups, restore jobs
- **MinIO** stores the actual backup files (S3-compatible)
## Tech Stack

- Python 3.12
- FastAPI
- SQLAlchemy (async) + asyncpg
- MinIO (S3-compatible object storage)
- PostgreSQL 16
- Docker Compose (local development)

## Project Structure

```
draas-backend/
├── app/
│   ├── main.py          # FastAPI entry point, CORS, router registration
│   ├── config.py        # Settings loaded from .env
│   ├── database.py      # Async SQLAlchemy engine and session
│   ├── models.py        # Database tables (users, machines, api_keys, backups, restore_jobs, alerts, audit_logs)
│   ├── schemas.py       # Pydantic request/response schemas
│   ├── auth.py          # Password hashing (bcrypt), JWT tokens, and API key auth
│   ├── storage.py       # MinIO client (upload, download, delete)
│   ├── audit.py         # Audit logging helper
│   └── routers/
│       ├── auth.py      # POST /api/auth/register, POST /api/auth/login
│       ├── machines.py  # CRUD /api/machines + API key management
│       ├── backups.py   # GET /api/backups, POST /api/backups/upload
│       ├── restore.py   # GET /api/restore, POST /api/restore
│       ├── alerts.py    # GET /api/alerts, PATCH read, DELETE
│       ├── reports.py   # GET /api/reports/dashboard
│       └── audit.py     # GET /api/audit (GDPR action log)
├── Dockerfile           # Container image for the backend
├── requirements.txt
├── .env.example
└── .gitignore
```

## Getting Started

### Prerequisites

- Python 3.12+
- Docker and Docker Compose

### 1. Start local services

From the **project root** (not this folder):

```bash
docker compose up -d
```

This starts PostgreSQL (port 5434) and MinIO (ports 9000/9001).

### 2. Configure environment

```bash
cp .env.example .env
```

Edit `.env` if needed (the defaults work with Docker Compose).

### 3. Install dependencies

```bash
pip install -r requirements.txt
```

### 4. Run the API

```bash
uvicorn app.main:app --reload
```

The API is available at `http://localhost:8000`.

## API Endpoints

| Method | Endpoint | Description | Auth |
|--------|----------|-------------|------|
| GET | `/health` | Health check | No |
| POST | `/api/auth/register` | Create a new user | No |
| POST | `/api/auth/login` | Log in and get a JWT token | No |
| GET | `/api/machines/` | List all machines | Yes |
| POST | `/api/machines/` | Register a new machine | Yes |
| GET | `/api/machines/{id}` | Get machine details | Yes |
| DELETE | `/api/machines/{id}` | Remove a machine | JWT |
| POST | `/api/machines/{id}/api-keys` | Create an API key for a machine | JWT |
| GET | `/api/machines/{id}/api-keys` | List API keys for a machine | JWT |
| DELETE | `/api/machines/{id}/api-keys/{key_id}` | Revoke an API key | JWT |
| GET | `/api/backups/` | List all backups | JWT |
| POST | `/api/backups/upload` | Upload a backup file (dashboard) | JWT |
| POST | `/api/backups/agent/upload` | Upload a backup file (agent) | API Key |
| GET | `/api/backups/{id}` | Get backup details | JWT |
| GET | `/api/restore/` | List restore jobs | Yes |
| POST | `/api/restore/` | Request a restore | Yes |
| GET | `/api/restore/{id}` | Get restore job status | Yes |
| GET | `/api/alerts/` | List alerts (filterable by read/severity) | JWT |
| PATCH | `/api/alerts/{id}/read` | Mark an alert as read | JWT |
| POST | `/api/alerts/read-all` | Mark all alerts as read | JWT |
| DELETE | `/api/alerts/{id}` | Delete an alert | JWT |
| GET | `/api/reports/dashboard` | Dashboard stats (machines, backups, storage) | JWT |
| GET | `/api/audit/` | Query audit log (filterable by action, resource) | JWT |

### Authentication

The API supports two authentication methods:

**JWT tokens** (for the dashboard/users): log in via `/api/auth/login`, then include the token in the `Authorization` header:

```
Authorization: Bearer <your_token>
```

**API keys** (for backup agents): create a key via `POST /api/machines/{id}/api-keys`, then include it in the `X-Api-Key` header:

```
X-Api-Key: draas_<your_key>
```

The raw API key is returned only once at creation — store it securely.

Interactive API documentation with a test interface is available at `http://localhost:8000/docs`.

## CI/CD

A GitHub Actions pipeline (`.github/workflows/ci.yml`) runs on every push to `develop` and on pull requests. It:

1. Spins up PostgreSQL and MinIO
2. Installs dependencies
3. Runs Ruff (linter) on the code
4. Starts the API and checks the health endpoint

## Environment Variables

| Variable | Description | Default |
|----------|-------------|---------|
| `APP_NAME` | Application name | DRAAS Backend |
| `DEBUG` | Enable debug mode | false |
| `SECRET_KEY` | JWT signing key | change-me-in-production |
| `ACCESS_TOKEN_EXPIRE_MINUTES` | Token expiry | 60 |
| `DATABASE_URL` | PostgreSQL connection string | postgresql+asyncpg://draas:draas@localhost:5434/draas |
| `CORS_ORIGINS` | Allowed CORS origins (comma-separated) | http://localhost:5173 |
| `MINIO_ENDPOINT` | MinIO host and port | localhost:9000 |
| `MINIO_ACCESS_KEY` | MinIO access key | minioadmin |
| `MINIO_SECRET_KEY` | MinIO secret key | minioadmin |
| `MINIO_BUCKET` | Bucket name for backups | backups |
| `MINIO_SECURE` | Use HTTPS for MinIO | false |
