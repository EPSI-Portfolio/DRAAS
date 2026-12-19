"""
DRAAS Backend — FastAPI application entry point.

Start with:  uvicorn app.main:app --reload
Docs at:     http://localhost:8000/docs
"""

from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.config import settings
from app.database import Base, engine
from app.routers import alerts, audit, auth, backups, machines, reports, restore


@asynccontextmanager
async def lifespan(app: FastAPI):
    # Create tables on startup (for development — use Alembic migrations in production)
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
    yield


app = FastAPI(
    title=settings.APP_NAME,
    version="0.1.0",
    lifespan=lifespan,
)

# Allow the React frontend to call the API
app.add_middleware(
    CORSMiddleware,
    allow_origins=[o.strip() for o in settings.CORS_ORIGINS.split(",")],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Register routers
app.include_router(auth.router)
app.include_router(machines.router)
app.include_router(backups.router)
app.include_router(restore.router)
app.include_router(alerts.router)
app.include_router(reports.router)
app.include_router(audit.router)


@app.get("/health")
async def health():
    return {"status": "ok", "service": settings.APP_NAME}
