# DRAAS Backend

Backend API for the DRAAS (Disaster Recovery as a Service) platform. Built with FastAPI, PostgreSQL, MinIO, and Redis.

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
- **Redis** handles caching and async job queues

## Tech Stack

- Python 3.12
- FastAPI
- SQLAlchemy (async) + asyncpg
- MinIO (S3-compatible object storage)
- PostgreSQL 16
- Redis 7
- Docker Compose (local development)

## Project Structure

```
draas-backend/
├── app/
│   ├── main.py          # FastAPI entry point, CORS, router registration
│   ├── config.py        # Settings loaded from .env
│   ├── database.py      # Async SQLAlchemy engine and session
│   ├── models.py        # Database tables (users, machines, backups, restore_jobs)
│   ├── schemas.py       # Pydantic request/response schemas
│   ├── auth.py          # Password hashing (bcrypt) and JWT tokens
│   ├── storage.py       # MinIO client (upload, download, delete)
│   └── routers/
│       ├── auth.py      # POST /api/auth/register, POST /api/auth/login
│       ├── machines.py  # CRUD /api/machines
│       ├── backups.py   # GET /api/backups, POST /api/backups/upload
│       └── restore.py   # GET /api/restore, POST /api/restore
├── docker-compose.yml   # PostgreSQL, MinIO, Redis (local dev only)
├── requirements.txt
├── .env.example
└── .gitignore
```

## Getting Started

### Prerequisites

- Python 3.12+
- Docker and Docker Compose

### 1. Start local services

```bash
docker compose up -d
```

This starts PostgreSQL (port 5434), MinIO (ports 9000/9001), and Redis (port 6379).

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
| DELETE | `/api/machines/{id}` | Remove a machine | Yes |
| GET | `/api/backups/` | List all backups | Yes |
| POST | `/api/backups/upload` | Upload a backup file | Yes |
| GET | `/api/backups/{id}` | Get backup details | Yes |
| GET | `/api/restore/` | List restore jobs | Yes |
| POST | `/api/restore/` | Request a restore | Yes |
| GET | `/api/restore/{id}` | Get restore job status | Yes |

### Authentication

The API uses JWT tokens. After logging in, include the token in the `Authorization` header:

```
Authorization: Bearer <your_token>
```

Interactive API documentation with a test interface is available at `http://localhost:8000/docs`.

## CI/CD

A GitHub Actions pipeline (`.github/workflows/ci.yml`) runs on every push to `develop` and on pull requests. It:

1. Spins up PostgreSQL, MinIO, and Redis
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
| `REDIS_URL` | Redis connection string | redis://localhost:6379/0 |
| `MINIO_ENDPOINT` | MinIO host and port | localhost:9000 |
| `MINIO_ACCESS_KEY` | MinIO access key | minioadmin |
| `MINIO_SECRET_KEY` | MinIO secret key | minioadmin |
| `MINIO_BUCKET` | Bucket name for backups | backups |
| `MINIO_SECURE` | Use HTTPS for MinIO | false |
